/*
 * Functional test harness for the encoder-resolution power-of-two feature.
 *
 * Unit under test (real firmware source, not a copy):
 *   30_DSP_Lib/DSP_MathFunction.c : Mlib_Srhbiton(), Mlib_CheckPowerOf2()
 *
 * The functions are used by 12_PositionHandle/POS_FdbCal.c and
 * 33_EncodeDecode/ENC_Absolute.c to derive encoder scaling shifts.
 *
 * Runs on the IAR Cortex-R52 simulator; prints machine-readable lines:
 *   TESTCASE <id> <PASS|FAIL> input=0x........ got=.. want=..
 *   SUMMARY total=.. pass=.. fail=..
 *   RESULT: PASS|FAIL
 */
#include <stdio.h>
#include "DSP_MathFunction.h"

static int g_total = 0;
static int g_fail = 0;

static void check(const char *id, int ok, unsigned int input, int got, int want)
{
    g_total++;
    if (!ok) {
        g_fail++;
        printf("TESTCASE %s FAIL input=0x%08X got=%d want=%d\n", id, input, got, want);
    } else {
        printf("TESTCASE %s PASS input=0x%08X got=%d\n", id, input, got);
    }
}

/* Independent reference model used for black-box comparison. */
static int ref_pow2(unsigned int x)
{
    int i;
    if (x == 0u) {
        return -1;
    }
    for (i = 0; i < 32; i++) {
        if (x == (1u << i)) {
            return i;
        }
    }
    return -1;
}

static unsigned int g_lcg = 0x12345678u;
static unsigned int lcg_next(void)
{
    g_lcg = g_lcg * 1664525u + 1013904223u;
    return g_lcg;
}

int main(void)
{
    int i, j, got, want;
    unsigned int x;

    /* ---- Boundary: zero and all-ones ---------------------------------- */
    got = Mlib_CheckPowerOf2(0u);
    check("BB-01-zero", got == -1, 0u, got, -1);
    got = Mlib_Srhbiton(0u, SRH_FROM_LSB);
    check("WB-01-lsb-zero", got == -1, 0u, got, -1);
    got = Mlib_Srhbiton(0u, SRH_FROM_MSB);
    check("WB-02-msb-zero", got == -1, 0u, got, -1);

    x = 0xFFFFFFFFu;
    got = Mlib_CheckPowerOf2(x);
    check("BB-02-all-ones", got == -1, x, got, -1);
    got = Mlib_Srhbiton(x, SRH_FROM_LSB);
    check("WB-03-lsb-all-ones", got == 0, x, got, 0);
    got = Mlib_Srhbiton(x, SRH_FROM_MSB);
    check("WB-04-msb-all-ones", got == 31, x, got, 31);

    /* ---- Every power of two, 0..31 ------------------------------------ */
    for (i = 0; i < 32; i++) {
        x = 1u << i;
        got = Mlib_CheckPowerOf2(x);
        check("BB-03-power", got == i, x, got, i);
        got = Mlib_Srhbiton(x, SRH_FROM_LSB);
        check("WB-05-lsb-power", got == i, x, got, i);
        got = Mlib_Srhbiton(x, SRH_FROM_MSB);
        check("WB-06-msb-power", got == i, x, got, i);
    }

    /* ---- Power + 1 must not be accepted (except 2^0+1 == 2) ----------- */
    for (i = 1; i < 31; i++) {
        x = (1u << i) + 1u;
        got = Mlib_CheckPowerOf2(x);
        check("BB-04-power-plus-1", got == -1, x, got, -1);
    }

    /* ---- Two-bit patterns: LSB and MSB differ ------------------------- */
    for (i = 0; i < 31; i++) {
        for (j = i + 1; j < 32; j++) {
            x = (1u << i) | (1u << j);
            got = Mlib_Srhbiton(x, SRH_FROM_LSB);
            check("WB-07-lsb-two-bits", got == i, x, got, i);
            got = Mlib_Srhbiton(x, SRH_FROM_MSB);
            check("WB-08-msb-two-bits", got == j, x, got, j);
            got = Mlib_CheckPowerOf2(x);
            check("BB-05-two-bits-not-power", got == -1, x, got, -1);
        }
    }

    /* ---- White-box: each LSB branch (low 16/8/4/2/1 bits zero) -------- */
    x = 0x00010000u; got = Mlib_Srhbiton(x, SRH_FROM_LSB);
    check("WB-09-lsb-16", got == 16, x, got, 16);
    x = 0x00000100u; got = Mlib_Srhbiton(x, SRH_FROM_LSB);
    check("WB-10-lsb-8", got == 8, x, got, 8);
    x = 0x00000010u; got = Mlib_Srhbiton(x, SRH_FROM_LSB);
    check("WB-11-lsb-4", got == 4, x, got, 4);
    x = 0x00000004u; got = Mlib_Srhbiton(x, SRH_FROM_LSB);
    check("WB-12-lsb-2", got == 2, x, got, 2);
    x = 0x00000002u; got = Mlib_Srhbiton(x, SRH_FROM_LSB);
    check("WB-13-lsb-1", got == 1, x, got, 1);

    /* ---- White-box: each MSB branch ----------------------------------- */
    x = 0x80000000u; got = Mlib_Srhbiton(x, SRH_FROM_MSB);
    check("WB-14-msb-31", got == 31, x, got, 31);
    x = 0x00008000u; got = Mlib_Srhbiton(x, SRH_FROM_MSB);
    check("WB-15-msb-15", got == 15, x, got, 15);

    /* ---- Black-box: deterministic random values vs reference ---------- */
    for (i = 0; i < 1000; i++) {
        x = lcg_next();
        got = Mlib_CheckPowerOf2(x);
        want = ref_pow2(x);
        check("BB-06-random", got == want, x, got, want);
    }

    /* ---- Feature level: encoder shift = log2(rev) - log2(pens) -------- */
    got = Mlib_CheckPowerOf2(8388608u) - Mlib_CheckPowerOf2(131072u);
    check("FB-01-shift-rev23-pens17", got == 6, 8388608u, got, 6);
    got = Mlib_CheckPowerOf2(8388608u) - Mlib_CheckPowerOf2(262144u);
    check("FB-02-shift-rev23-pens18", got == 5, 8388608u, got, 5);
    got = Mlib_CheckPowerOf2(8388608u) - Mlib_CheckPowerOf2(8388608u);
    check("FB-03-shift-same", got == 0, 8388608u, got, 0);

    /* Non-power resolution returns -1; documented as invalid input. */
    got = Mlib_CheckPowerOf2(10000u);
    check("FB-04-non-power-detected", got == -1, 10000u, got, -1);

    /* Risk observation (not a failure of this function): callers compute
     * shift = log2(rev) - log2(pens). With a non-power resolution the second
     * term is -1, so the shift silently becomes 24 instead of being rejected.
     */
    got = Mlib_CheckPowerOf2(8388608u) - Mlib_CheckPowerOf2(10000u);
    printf("RISK FB-05-non-power-shift shift=%d (invalid input; caller does not guard)\n", got);

    printf("SUMMARY total=%d pass=%d fail=%d\n", g_total, g_total - g_fail, g_fail);
    printf("RESULT: %s\n", (g_fail == 0) ? "PASS" : "FAIL");
    return (g_fail == 0) ? 0 : 1;
}
