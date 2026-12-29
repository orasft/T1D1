#include <stdint.h>
#include <stddef.h>
static uint16_t T[256]; static int init = 0;
uint16_t crc16(uint16_t crc, const unsigned char *p, size_t n) {
  if (!init) { for (int i = 0; i < 256; i++) { uint16_t c = i; for (int k = 0; k < 8; k++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1; T[i] = c; } init = 1; }
  while (n--) crc = (crc >> 8) ^ T[(crc ^ *p++) & 0xFF];
  return crc;
}
