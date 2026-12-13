/*
 * A game inside a zip (the chain build: FrCast lists zips holding a game and hands the .zip itself; its
 * docs/frcast.md, "Zipped games")
 */
#ifndef FRNES_ZIP_H
#define FRNES_ZIP_H

#include <stdint.h>

// whether path ends in .zip (any case)
int zip_is(const char* path);
// the zip's first entry with a game's extension (.nes, .fds, .unf, .unif, .nsf; in a folder or not, stored or
// deflated), inflated into a malloc'd buffer of *size bytes: NULL when there's none or it can't be read
uint8_t* zip_load(const char* path, uint32_t* size);

#endif
