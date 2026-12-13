/*
 * A game inside a zip (the chain build: FrCast lists zips holding a game and hands the .zip itself; its
 * docs/frcast.md, "Zipped games")
 */
#ifndef FRNES_ZIP_H
#define FRNES_ZIP_H

#include <stdint.h>

// the largest game a 16 MB console holds: loading needs about 160 kB and the game twice (the file, then the ROM and
// CHR copies cartridge.c makes; a zip's packed data is gone by then), and the heap has 14.1 MB (_end 0x8c1cd8f0 to the
// kernel stack). Measured on BLUE 2026-12-12 with StarTropics 2 (512 kB, zipped 288 kB): 157 kB before the load, 1.22 MB
// at its end, 783 kB used while playing. 6 MB leaves 1.4 MB at the load's peak, and room for a VMU save's bzip2 (4.4 MB)
// while playing. (The same game unzipped needs the same, so chain_main.c refuses a bigger file too, and FrCast's
// zip_size_max stays 0 for FrNES; FrNES takes at most 2 MB of PRG ROM and 2 MB of CHR ROM anyway, MAXIMUM_ROM_SIZE)
#define ZIP_GAME_MAX (6 * 1024 * 1024)

// whether path ends in .zip (any case)
int zip_is(const char* path);
// the zip's first entry with a game's extension (.nes, .fds, .unf, .unif, .nsf; in a folder or not, stored or
// deflated), inflated into a malloc'd buffer of *size bytes: NULL when there's none or it can't be read
uint8_t* zip_load(const char* path, uint32_t* size);

#endif
