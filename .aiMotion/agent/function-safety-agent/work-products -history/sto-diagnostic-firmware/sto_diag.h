#ifndef STO_DIAG_H
#define STO_DIAG_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define STO_DIAG_UART_MAX_PAYLOAD 48u
#define STO_DIAG_UART_RX_BUFFER_SIZE 96u

typedef enum
{
    STO_DIAG_STATE_POWER_ON_INIT = 0,
    STO_DIAG_STATE_STARTUP_SELF_TEST,
    STO_DIAG_STATE_READY,
    STO_DIAG_STATE_DRIVE_RUNNING,
    STO_DIAG_STATE_STO_ACTIVE,
    STO_DIAG_STATE_DIAGNOSTIC_FAULT
} sto_diag_state_t;

typedef enum
{
    STO_DIAG_FAULT_NONE = 0,
    STO_DIAG_FAULT_SUPPLY_5V_DIGITAL,
    STO_DIAG_FAULT_SUPPLY_33V_DIGITAL,
    STO_DIAG_FAULT_SUPPLY_5V_ANALOG,
    STO_DIAG_FAULT_SUPPLY_33V_ANALOG,
    STO_DIAG_FAULT_SUPPLY_MONITOR_PLAUSIBILITY,
    STO_DIAG_FAULT_OPTO_A_NO_RESPONSE,
    STO_DIAG_FAULT_OPTO_B_NO_RESPONSE,
    STO_DIAG_FAULT_OPTO_A_STUCK,
    STO_DIAG_FAULT_OPTO_B_STUCK,
    STO_DIAG_FAULT_OPTO_COMMON_TEST_PATH,
    STO_DIAG_FAULT_BUFFER_PROPAGATION,
    STO_DIAG_FAULT_BUFFER_INHIBIT,
    STO_DIAG_FAULT_BUFFER_FEEDBACK_STUCK,
    STO_DIAG_FAULT_CHANNEL_A_PLAUSIBILITY,
    STO_DIAG_FAULT_CHANNEL_B_PLAUSIBILITY,
    STO_DIAG_FAULT_CHANNEL_AB_MISMATCH,
    STO_DIAG_FAULT_EDM_PLAUSIBILITY,
    STO_DIAG_FAULT_UART_TIMEOUT,
    STO_DIAG_FAULT_UART_CRC,
    STO_DIAG_FAULT_INTERNAL_SEQUENCE
} sto_diag_fault_t;

typedef enum
{
    STO_DIAG_UART_MSG_HELLO = 1,
    STO_DIAG_UART_MSG_HEARTBEAT = 2,
    STO_DIAG_UART_MSG_STATUS = 3,
    STO_DIAG_UART_MSG_FAULT_EVENT = 4,
    STO_DIAG_UART_MSG_TEST_RESULT = 5,
    STO_DIAG_UART_MSG_RESET_REQUEST = 6,
    STO_DIAG_UART_MSG_ACK = 7,
    STO_DIAG_UART_MSG_NACK = 8
} sto_diag_uart_msg_t;

typedef struct
{
    bool sto1_en_active_high;
    bool sto2_en_active_high;
    bool sto1_fb_active_high;
    bool sto2_fb_active_high;
    bool edm_active_high;
    bool supply_det_normal_high;
    bool buf_fb_active_high;
} sto_diag_polarity_t;

typedef struct
{
    uint16_t debounce_ms;
    uint16_t mismatch_timeout_ms;
    uint16_t consistency_period_ms;
    uint16_t adc_period_ms;
    uint16_t heartbeat_period_ms;
    uint16_t uart_timeout_ms;
    uint16_t opto_pulse_ms;
    uint16_t opto_settle_ms;
    uint16_t opto_return_ms;
    uint16_t buffer_pulse_ms;
    uint16_t buffer_settle_ms;
    uint16_t analog_filter_ms;
    uint16_t adc_p5m_low_mv;
    uint16_t adc_p5m_high_mv;
    uint16_t adc_p33_low_mv;
    uint16_t adc_p33_high_mv;
} sto_diag_config_t;

typedef struct
{
    bool sto1_en;
    bool sto2_en;
    bool sto1_fb;
    bool sto2_fb;
    bool edm;
    bool p5m_det;
    bool p33_det;
    bool buf_fb;
    uint16_t p5m_mv;
    uint16_t p33_mv;
} sto_diag_sample_t;

typedef struct
{
    sto_diag_state_t state;
    sto_diag_fault_t fault;
    uint32_t fault_timestamp_ms;
    sto_diag_sample_t raw;
    sto_diag_sample_t filtered;
    uint16_t mismatch_elapsed_ms;
    uint16_t uart_silence_ms;
    uint16_t crc_error_count;
    uint16_t sequence_error_count;
    uint8_t tx_sequence;
    uint8_t rx_sequence_expected;
    bool pwm_permission;
    bool startup_tests_done;
    bool peer_alive;
} sto_diag_context_t;

typedef struct
{
    bool (*read_sto1_en)(void);
    bool (*read_sto2_en)(void);
    bool (*read_sto1_fb)(void);
    bool (*read_sto2_fb)(void);
    bool (*read_edm)(void);
    bool (*read_p5m_det)(void);
    bool (*read_p33_det)(void);
    bool (*read_buf_fb)(void);
    uint16_t (*read_p5m_mv)(void);
    uint16_t (*read_p33_mv)(void);
    void (*write_sto_test)(bool active);
    void (*write_rz_buf_test)(bool active);
    void (*set_pwm_permission)(bool enabled);
    void (*uart_send)(const uint8_t *data, uint16_t length);
    uint32_t (*get_time_ms)(void);
} sto_diag_platform_t;

void sto_diag_init(const sto_diag_config_t *config,
                   const sto_diag_polarity_t *polarity,
                   const sto_diag_platform_t *platform);
void sto_diag_1ms_task(void);
void sto_diag_run_startup_self_test(void);
void sto_diag_on_supply_irq(void);
void sto_diag_on_uart_rx_byte(uint8_t byte);
void sto_diag_request_fault_reset(void);
const sto_diag_context_t *sto_diag_get_context(void);

#ifdef __cplusplus
}
#endif

#endif