#include "sto_diag.h"

#define STO_DIAG_SOF0 0xA5u
#define STO_DIAG_SOF1 0x5Au
#define STO_DIAG_PROTOCOL_VERSION 0x01u

typedef struct
{
    uint16_t counter;
    bool value;
} sto_diag_debounce_t;

typedef enum
{
    UART_RX_SOF0 = 0,
    UART_RX_SOF1,
    UART_RX_VERSION,
    UART_RX_TYPE,
    UART_RX_SEQUENCE,
    UART_RX_LENGTH,
    UART_RX_PAYLOAD,
    UART_RX_CRC0,
    UART_RX_CRC1
} uart_rx_state_t;

typedef struct
{
    uart_rx_state_t state;
    uint8_t type;
    uint8_t sequence;
    uint8_t length;
    uint8_t index;
    uint8_t payload[STO_DIAG_UART_MAX_PAYLOAD];
    uint16_t crc_received;
} uart_parser_t;

static sto_diag_config_t g_config;
static sto_diag_polarity_t g_polarity;
static sto_diag_platform_t g_platform;
static sto_diag_context_t g_context;
static uart_parser_t g_uart;
static sto_diag_debounce_t g_db_sto1_en;
static sto_diag_debounce_t g_db_sto2_en;
static sto_diag_debounce_t g_db_sto1_fb;
static sto_diag_debounce_t g_db_sto2_fb;
static sto_diag_debounce_t g_db_edm;
static uint16_t g_consistency_tick;
static uint16_t g_adc_tick;
static uint16_t g_heartbeat_tick;
static uint16_t g_p5m_analog_fault_ms;
static uint16_t g_p33_analog_fault_ms;

static bool normalize(bool raw, bool active_high)
{
    return active_high ? raw : !raw;
}

static uint16_t crc16_ccitt(const uint8_t *data, uint16_t length)
{
    uint16_t crc = 0xFFFFu;
    for (uint16_t i = 0u; i < length; ++i)
    {
        crc ^= (uint16_t)data[i] << 8;
        for (uint8_t bit = 0u; bit < 8u; ++bit)
        {
            if ((crc & 0x8000u) != 0u)
            {
                crc = (uint16_t)((crc << 1) ^ 0x1021u);
            }
            else
            {
                crc <<= 1;
            }
        }
    }
    return crc;
}

static void platform_set_pwm_permission(bool enabled)
{
    g_context.pwm_permission = enabled;
    if (g_platform.set_pwm_permission != 0)
    {
        g_platform.set_pwm_permission(enabled);
    }
}

static void latch_fault(sto_diag_fault_t fault)
{
    if (g_context.fault == STO_DIAG_FAULT_NONE)
    {
        g_context.fault = fault;
        g_context.fault_timestamp_ms = g_platform.get_time_ms();
    }

    g_context.state = STO_DIAG_STATE_DIAGNOSTIC_FAULT;
    platform_set_pwm_permission(false);
}

static void send_frame(sto_diag_uart_msg_t type, const uint8_t *payload, uint8_t length)
{
    uint8_t frame[STO_DIAG_UART_MAX_PAYLOAD + 8u];
    uint16_t crc;
    uint16_t index = 0u;

    if ((length > STO_DIAG_UART_MAX_PAYLOAD) || (g_platform.uart_send == 0))
    {
        return;
    }

    frame[index++] = STO_DIAG_SOF0;
    frame[index++] = STO_DIAG_SOF1;
    frame[index++] = STO_DIAG_PROTOCOL_VERSION;
    frame[index++] = (uint8_t)type;
    frame[index++] = g_context.tx_sequence++;
    frame[index++] = length;
    for (uint8_t i = 0u; i < length; ++i)
    {
        frame[index++] = payload[i];
    }

    crc = crc16_ccitt(&frame[2], (uint16_t)(index - 2u));
    frame[index++] = (uint8_t)(crc >> 8);
    frame[index++] = (uint8_t)(crc & 0xFFu);
    g_platform.uart_send(frame, index);
}

static void send_status(void)
{
    uint8_t payload[14];
    payload[0] = (uint8_t)g_context.state;
    payload[1] = (uint8_t)g_context.fault;
    payload[2] = g_context.filtered.sto1_en ? 1u : 0u;
    payload[3] = g_context.filtered.sto2_en ? 1u : 0u;
    payload[4] = g_context.filtered.sto1_fb ? 1u : 0u;
    payload[5] = g_context.filtered.sto2_fb ? 1u : 0u;
    payload[6] = g_context.filtered.edm ? 1u : 0u;
    payload[7] = g_context.filtered.p5m_det ? 1u : 0u;
    payload[8] = g_context.filtered.p33_det ? 1u : 0u;
    payload[9] = (uint8_t)(g_context.raw.p5m_mv >> 8);
    payload[10] = (uint8_t)(g_context.raw.p5m_mv & 0xFFu);
    payload[11] = (uint8_t)(g_context.raw.p33_mv >> 8);
    payload[12] = (uint8_t)(g_context.raw.p33_mv & 0xFFu);
    payload[13] = g_context.pwm_permission ? 1u : 0u;
    send_frame(STO_DIAG_UART_MSG_STATUS, payload, sizeof(payload));
}

static void debounce_update(sto_diag_debounce_t *debounce, bool raw, uint16_t threshold)
{
    if (raw == debounce->value)
    {
        debounce->counter = 0u;
        return;
    }

    if (debounce->counter < threshold)
    {
        debounce->counter++;
    }

    if (debounce->counter >= threshold)
    {
        debounce->value = raw;
        debounce->counter = 0u;
    }
}

static void sample_inputs(void)
{
    g_context.raw.sto1_en = normalize(g_platform.read_sto1_en(), g_polarity.sto1_en_active_high);
    g_context.raw.sto2_en = normalize(g_platform.read_sto2_en(), g_polarity.sto2_en_active_high);
    g_context.raw.sto1_fb = normalize(g_platform.read_sto1_fb(), g_polarity.sto1_fb_active_high);
    g_context.raw.sto2_fb = normalize(g_platform.read_sto2_fb(), g_polarity.sto2_fb_active_high);
    g_context.raw.edm = normalize(g_platform.read_edm(), g_polarity.edm_active_high);
    g_context.raw.p5m_det = normalize(g_platform.read_p5m_det(), g_polarity.supply_det_normal_high);
    g_context.raw.p33_det = normalize(g_platform.read_p33_det(), g_polarity.supply_det_normal_high);
    g_context.raw.buf_fb = normalize(g_platform.read_buf_fb(), g_polarity.buf_fb_active_high);
    g_context.raw.p5m_mv = g_platform.read_p5m_mv();
    g_context.raw.p33_mv = g_platform.read_p33_mv();

    debounce_update(&g_db_sto1_en, g_context.raw.sto1_en, g_config.debounce_ms);
    debounce_update(&g_db_sto2_en, g_context.raw.sto2_en, g_config.debounce_ms);
    debounce_update(&g_db_sto1_fb, g_context.raw.sto1_fb, g_config.debounce_ms);
    debounce_update(&g_db_sto2_fb, g_context.raw.sto2_fb, g_config.debounce_ms);
    debounce_update(&g_db_edm, g_context.raw.edm, g_config.debounce_ms);

    g_context.filtered.sto1_en = g_db_sto1_en.value;
    g_context.filtered.sto2_en = g_db_sto2_en.value;
    g_context.filtered.sto1_fb = g_db_sto1_fb.value;
    g_context.filtered.sto2_fb = g_db_sto2_fb.value;
    g_context.filtered.edm = g_db_edm.value;
    g_context.filtered.p5m_det = g_context.raw.p5m_det;
    g_context.filtered.p33_det = g_context.raw.p33_det;
    g_context.filtered.buf_fb = g_context.raw.buf_fb;
}

static void evaluate_digital_supply(void)
{
    if (!g_context.raw.p5m_det)
    {
        latch_fault(STO_DIAG_FAULT_SUPPLY_5V_DIGITAL);
    }
    else if (!g_context.raw.p33_det)
    {
        latch_fault(STO_DIAG_FAULT_SUPPLY_33V_DIGITAL);
    }
}

static void evaluate_analog_supply(void)
{
    bool p5m_bad = (g_context.raw.p5m_mv < g_config.adc_p5m_low_mv) ||
                   (g_context.raw.p5m_mv > g_config.adc_p5m_high_mv);
    bool p33_bad = (g_context.raw.p33_mv < g_config.adc_p33_low_mv) ||
                   (g_context.raw.p33_mv > g_config.adc_p33_high_mv);

    if (p5m_bad)
    {
        if (g_p5m_analog_fault_ms < g_config.analog_filter_ms)
        {
            g_p5m_analog_fault_ms++;
        }
    }
    else
    {
        g_p5m_analog_fault_ms = 0u;
    }

    if (p33_bad)
    {
        if (g_p33_analog_fault_ms < g_config.analog_filter_ms)
        {
            g_p33_analog_fault_ms++;
        }
    }
    else
    {
        g_p33_analog_fault_ms = 0u;
    }

    if (g_p5m_analog_fault_ms >= g_config.analog_filter_ms)
    {
        latch_fault(STO_DIAG_FAULT_SUPPLY_5V_ANALOG);
    }
    else if (g_p33_analog_fault_ms >= g_config.analog_filter_ms)
    {
        latch_fault(STO_DIAG_FAULT_SUPPLY_33V_ANALOG);
    }
}

static void evaluate_consistency(void)
{
    bool channel_a_ok = (g_context.filtered.sto1_en == g_context.filtered.sto1_fb);
    bool channel_b_ok = (g_context.filtered.sto2_en == g_context.filtered.sto2_fb);
    bool channels_match = (g_context.filtered.sto1_en == g_context.filtered.sto2_en);
    bool expected_edm = g_context.filtered.sto1_en && g_context.filtered.sto2_en;

    if (!channel_a_ok)
    {
        latch_fault(STO_DIAG_FAULT_CHANNEL_A_PLAUSIBILITY);
        return;
    }

    if (!channel_b_ok)
    {
        latch_fault(STO_DIAG_FAULT_CHANNEL_B_PLAUSIBILITY);
        return;
    }

    if (!channels_match)
    {
        if (g_context.mismatch_elapsed_ms < g_config.mismatch_timeout_ms)
        {
            g_context.mismatch_elapsed_ms = (uint16_t)(g_context.mismatch_elapsed_ms + g_config.consistency_period_ms);
        }
        if (g_context.mismatch_elapsed_ms >= g_config.mismatch_timeout_ms)
        {
            latch_fault(STO_DIAG_FAULT_CHANNEL_AB_MISMATCH);
        }
        return;
    }

    g_context.mismatch_elapsed_ms = 0u;
    if (g_context.filtered.edm != expected_edm)
    {
        latch_fault(STO_DIAG_FAULT_EDM_PLAUSIBILITY);
    }
}

static bool wait_ms_and_sample(uint16_t delay_ms)
{
    uint32_t start = g_platform.get_time_ms();
    while ((uint32_t)(g_platform.get_time_ms() - start) < delay_ms)
    {
        sample_inputs();
        evaluate_digital_supply();
        if (g_context.fault != STO_DIAG_FAULT_NONE)
        {
            return false;
        }
    }
    return true;
}

static bool run_optocoupler_test(void)
{
    bool baseline_a;
    bool baseline_b;

    platform_set_pwm_permission(false);
    sample_inputs();
    baseline_a = g_context.raw.sto1_fb;
    baseline_b = g_context.raw.sto2_fb;

    g_platform.write_sto_test(true);
    if (!wait_ms_and_sample(g_config.opto_settle_ms))
    {
        g_platform.write_sto_test(false);
        return false;
    }

    sample_inputs();
    if ((g_context.raw.sto1_fb == baseline_a) && (g_context.raw.sto2_fb == baseline_b))
    {
        latch_fault(STO_DIAG_FAULT_OPTO_COMMON_TEST_PATH);
    }
    else if (g_context.raw.sto1_fb == baseline_a)
    {
        latch_fault(STO_DIAG_FAULT_OPTO_A_NO_RESPONSE);
    }
    else if (g_context.raw.sto2_fb == baseline_b)
    {
        latch_fault(STO_DIAG_FAULT_OPTO_B_NO_RESPONSE);
    }

    if (!wait_ms_and_sample(g_config.opto_pulse_ms))
    {
        g_platform.write_sto_test(false);
        return false;
    }

    g_platform.write_sto_test(false);
    if (!wait_ms_and_sample(g_config.opto_return_ms))
    {
        return false;
    }

    sample_inputs();
    if (g_context.raw.sto1_fb != baseline_a)
    {
        latch_fault(STO_DIAG_FAULT_OPTO_A_STUCK);
    }
    if (g_context.raw.sto2_fb != baseline_b)
    {
        latch_fault(STO_DIAG_FAULT_OPTO_B_STUCK);
    }

    return g_context.fault == STO_DIAG_FAULT_NONE;
}

static bool run_buffer_test(void)
{
    bool baseline;

    platform_set_pwm_permission(false);
    sample_inputs();
    baseline = g_context.raw.buf_fb;

    g_platform.write_rz_buf_test(true);
    if (!wait_ms_and_sample(g_config.buffer_settle_ms))
    {
        g_platform.write_rz_buf_test(false);
        return false;
    }

    sample_inputs();
    if (g_context.raw.buf_fb == baseline)
    {
        latch_fault(STO_DIAG_FAULT_BUFFER_PROPAGATION);
    }

    if (!wait_ms_and_sample(g_config.buffer_pulse_ms))
    {
        g_platform.write_rz_buf_test(false);
        return false;
    }

    g_platform.write_rz_buf_test(false);
    if (!wait_ms_and_sample(g_config.buffer_settle_ms))
    {
        return false;
    }

    sample_inputs();
    if (g_context.raw.buf_fb != baseline)
    {
        latch_fault(STO_DIAG_FAULT_BUFFER_FEEDBACK_STUCK);
    }

    return g_context.fault == STO_DIAG_FAULT_NONE;
}

static void process_frame(uint8_t type, uint8_t sequence, const uint8_t *payload, uint8_t length)
{
    (void)payload;
    g_context.uart_silence_ms = 0u;
    g_context.peer_alive = true;

    if (sequence != g_context.rx_sequence_expected)
    {
        g_context.sequence_error_count++;
        g_context.rx_sequence_expected = (uint8_t)(sequence + 1u);
    }
    else
    {
        g_context.rx_sequence_expected++;
    }

    if (type == (uint8_t)STO_DIAG_UART_MSG_HEARTBEAT)
    {
        send_frame(STO_DIAG_UART_MSG_ACK, &sequence, 1u);
    }
    else if (type == (uint8_t)STO_DIAG_UART_MSG_RESET_REQUEST)
    {
        if (length == 1u && payload[0] == 0xA5u)
        {
            sto_diag_request_fault_reset();
        }
    }
}

void sto_diag_init(const sto_diag_config_t *config,
                   const sto_diag_polarity_t *polarity,
                   const sto_diag_platform_t *platform)
{
    g_config = *config;
    g_polarity = *polarity;
    g_platform = *platform;
    g_context.state = STO_DIAG_STATE_POWER_ON_INIT;
    g_context.fault = STO_DIAG_FAULT_NONE;
    g_context.rx_sequence_expected = 0u;
    g_uart.state = UART_RX_SOF0;
    platform_set_pwm_permission(false);
    sample_inputs();
}

void sto_diag_1ms_task(void)
{
    if (g_context.state == STO_DIAG_STATE_DIAGNOSTIC_FAULT)
    {
        platform_set_pwm_permission(false);
    }

    sample_inputs();
    evaluate_digital_supply();

    if (++g_consistency_tick >= g_config.consistency_period_ms)
    {
        g_consistency_tick = 0u;
        evaluate_consistency();
    }

    if (++g_adc_tick >= g_config.adc_period_ms)
    {
        g_adc_tick = 0u;
        evaluate_analog_supply();
    }

    if (++g_heartbeat_tick >= g_config.heartbeat_period_ms)
    {
        g_heartbeat_tick = 0u;
        send_status();
    }

    if (g_context.uart_silence_ms < g_config.uart_timeout_ms)
    {
        g_context.uart_silence_ms++;
    }
    else
    {
        g_context.peer_alive = false;
    }
}

void sto_diag_run_startup_self_test(void)
{
    g_context.state = STO_DIAG_STATE_STARTUP_SELF_TEST;
    platform_set_pwm_permission(false);
    sample_inputs();
    evaluate_digital_supply();
    evaluate_analog_supply();

    if (g_context.fault == STO_DIAG_FAULT_NONE)
    {
        (void)run_optocoupler_test();
    }

    if (g_context.fault == STO_DIAG_FAULT_NONE)
    {
        (void)run_buffer_test();
    }

    if (g_context.fault == STO_DIAG_FAULT_NONE)
    {
        g_context.startup_tests_done = true;
        g_context.state = STO_DIAG_STATE_READY;
    }
}

void sto_diag_on_supply_irq(void)
{
    sample_inputs();
    evaluate_digital_supply();
}

void sto_diag_on_uart_rx_byte(uint8_t byte)
{
    uint8_t crc_buffer[STO_DIAG_UART_MAX_PAYLOAD + 4u];
    uint16_t crc_calc;

    switch (g_uart.state)
    {
        case UART_RX_SOF0:
            g_uart.state = (byte == STO_DIAG_SOF0) ? UART_RX_SOF1 : UART_RX_SOF0;
            break;
        case UART_RX_SOF1:
            g_uart.state = (byte == STO_DIAG_SOF1) ? UART_RX_VERSION : UART_RX_SOF0;
            break;
        case UART_RX_VERSION:
            g_uart.state = (byte == STO_DIAG_PROTOCOL_VERSION) ? UART_RX_TYPE : UART_RX_SOF0;
            break;
        case UART_RX_TYPE:
            g_uart.type = byte;
            g_uart.state = UART_RX_SEQUENCE;
            break;
        case UART_RX_SEQUENCE:
            g_uart.sequence = byte;
            g_uart.state = UART_RX_LENGTH;
            break;
        case UART_RX_LENGTH:
            g_uart.length = byte;
            g_uart.index = 0u;
            if (g_uart.length > STO_DIAG_UART_MAX_PAYLOAD)
            {
                g_uart.state = UART_RX_SOF0;
            }
            else
            {
                g_uart.state = (g_uart.length == 0u) ? UART_RX_CRC0 : UART_RX_PAYLOAD;
            }
            break;
        case UART_RX_PAYLOAD:
            g_uart.payload[g_uart.index++] = byte;
            if (g_uart.index >= g_uart.length)
            {
                g_uart.state = UART_RX_CRC0;
            }
            break;
        case UART_RX_CRC0:
            g_uart.crc_received = (uint16_t)byte << 8;
            g_uart.state = UART_RX_CRC1;
            break;
        case UART_RX_CRC1:
            g_uart.crc_received |= byte;
            crc_buffer[0] = STO_DIAG_PROTOCOL_VERSION;
            crc_buffer[1] = g_uart.type;
            crc_buffer[2] = g_uart.sequence;
            crc_buffer[3] = g_uart.length;
            for (uint8_t i = 0u; i < g_uart.length; ++i)
            {
                crc_buffer[4u + i] = g_uart.payload[i];
            }
            crc_calc = crc16_ccitt(crc_buffer, (uint16_t)(4u + g_uart.length));
            if (crc_calc == g_uart.crc_received)
            {
                process_frame(g_uart.type, g_uart.sequence, g_uart.payload, g_uart.length);
            }
            else
            {
                g_context.crc_error_count++;
            }
            g_uart.state = UART_RX_SOF0;
            break;
        default:
            g_uart.state = UART_RX_SOF0;
            break;
    }
}

void sto_diag_request_fault_reset(void)
{
    if (g_context.state == STO_DIAG_STATE_DIAGNOSTIC_FAULT)
    {
        platform_set_pwm_permission(false);
        g_context.fault = STO_DIAG_FAULT_NONE;
        g_context.state = STO_DIAG_STATE_POWER_ON_INIT;
        g_context.startup_tests_done = false;
    }
}

const sto_diag_context_t *sto_diag_get_context(void)
{
    return &g_context;
}