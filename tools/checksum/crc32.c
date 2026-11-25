/*
 * crc32.c - print the CRC-32 (IEEE 802.3, same as zlib) of one or more files.
 *
 * Part of the MapleLoan RPA lab: the Dispatcher records a fingerprint of the
 * daily manifest so an auditor can prove which file produced which queue items.
 * The robot itself uses SHA-256 (ComputeFileSha256.cs); this small C tool is
 * the "legacy batch utility" version of the same control, and CI checks that it
 * agrees with Python's zlib.crc32.
 *
 * Build:  gcc -std=c11 -O2 -Wall -Wextra -o crc32 crc32.c
 * Usage:  ./crc32 input/Daily_Loan_Manifest.xlsx
 */
#include <stdint.h>
#include <stdio.h>

static uint32_t table[256];

static void build_table(void) {
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t c = i;
        for (int k = 0; k < 8; k++)
            c = (c & 1u) ? 0xEDB88320u ^ (c >> 1) : c >> 1;
        table[i] = c;
    }
}

static int crc_file(const char *path, uint32_t *out) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    unsigned char buf[8192];
    size_t n;
    uint32_t crc = 0xFFFFFFFFu;
    while ((n = fread(buf, 1, sizeof buf, f)) > 0)
        for (size_t i = 0; i < n; i++)
            crc = table[(crc ^ buf[i]) & 0xFFu] ^ (crc >> 8);
    int err = ferror(f);
    fclose(f);
    if (err) return -1;
    *out = crc ^ 0xFFFFFFFFu;
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s FILE...\n", argv[0]);
        return 2;
    }
    build_table();
    int status = 0;
    for (int i = 1; i < argc; i++) {
        uint32_t crc;
        if (crc_file(argv[i], &crc) != 0) {
            fprintf(stderr, "crc32: cannot read %s\n", argv[i]);
            status = 1;
            continue;
        }
        printf("%08x  %s\n", crc, argv[i]);
    }
    return status;
}
