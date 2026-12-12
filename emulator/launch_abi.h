/**
 * launch_abi.h - the menu / emulator chain's launch block (FrGEN's, shared by FrSNES; meant for FrNES and FrPCE unchanged)
 *
 * By Matt Slevinsky (maslevin)
 *
 * The menus and each emulator are separate programs (raw .bin files beside each other on the disc, the SD card or
 * dcload's /pc): the menu program writes a launch block at a fixed address in main RAM and exec's (KOS arch_exec) the
 * emulator for the chosen file; the emulator reads the block first thing, plays, writes its result into the block and
 * exec's the menu program back. The block survives the exec and the next program's start: it sits at
 * LAUNCH_ABI_ADDRESS, 128 kB under the top of the 16 MB of RAM, above any heap at a program's start and below the
 * startup's stack use. Nothing in it is Genesis-specific: the emulator's own settings travel as an opaque blob
 * (emulator_settings), the menu's own state as another (menu_state), each with its size; each program copies the block
 * out before it allocates.
 *
 * Versioning: a program that finds another LAUNCH_ABI_VERSION (or a bad CRC) ignores the block (the menu starts fresh;
 * an emulator started without a block goes back to the menu). New fields go at the end, sizes grow, the version moves.
 */
#ifndef LAUNCH_ABI_H
#define LAUNCH_ABI_H

#include <stdint.h>

#define LAUNCH_ABI_ADDRESS 0x8cfe0000u
#define LAUNCH_ABI_MAGIC 0x414c5246u        // "FRLA"
#define LAUNCH_ABI_VERSION 1

#define LAUNCH_PATH_LENGTH 256
#define LAUNCH_MESSAGE_LENGTH 128
#define LAUNCH_EMULATOR_SETTINGS_SIZE 1024
#define LAUNCH_MENU_STATE_SIZE 2048

// the block's direction
#define LAUNCH_TO_EMULATOR 1
#define LAUNCH_TO_MENU 2

// where the programs came from (the menu looks for the emulators there, the emulator for the menu)
#define LAUNCH_MEDIUM_UNKNOWN 0
#define LAUNCH_MEDIUM_CD 1                  // /cd (the disc, GDEMU)
#define LAUNCH_MEDIUM_SD 2                  // /sd (the SD card adapter)
#define LAUNCH_MEDIUM_PC 3                  // /pc (dcload)

// menu -> emulator: what to do
#define LAUNCH_PLAY 0                       // play the file
#define LAUNCH_PLAY_MOVIE 1                 // play the file with the recorded input in aux_path
#define LAUNCH_RECORD 2                     // play the file, recording the input into the directory in aux_path

// emulator -> menu: how it went (result: 0 played, else failed to start)
#define LAUNCH_STATUS_RECORDED 0x0001       // a recording was saved (message: its path)
#define LAUNCH_STATUS_SD_WRITTEN 0x0002     // the SD card was written (saves, states, movies): already synced

typedef struct {
    // the header: the CRC32 covers everything after it (size bytes in all)
    uint32_t magic;
    uint32_t version;
    uint32_t size;
    uint32_t crc32;
    uint32_t direction;                     // LAUNCH_TO_*
    uint32_t medium;                        // LAUNCH_MEDIUM_*: where the program writing it was loaded from
    // menu -> emulator
    char system[16];                        // "genesis", "snes", "nes", "pce" (the menus' table)
    char emulator[16];                      // "FrGEN", "FrNES", "FrPCE"
    uint32_t action;                        // LAUNCH_PLAY ...
    char path[LAUNCH_PATH_LENGTH];          // the ROM / disc image
    char aux_path[LAUNCH_PATH_LENGTH];      // the movie to play, the directory to record into
    char return_binary[LAUNCH_PATH_LENGTH]; // the menu program to exec back (its own path)
    uint32_t emulator_settings_size;
    uint8_t emulator_settings[LAUNCH_EMULATOR_SETTINGS_SIZE];   // the emulator's own (FrGEN: frgen_settings_t, FrSNES: frsnes_settings_t)
    uint32_t menu_state_size;
    uint8_t menu_state[LAUNCH_MENU_STATE_SIZE];                 // the menu's own, handed back as it was
    // emulator -> menu
    int32_t result;
    uint32_t status;                        // LAUNCH_STATUS_*
    uint32_t content_id;                    // the game's id (FrGEN: the cartridge's CRC32), 0 if none
    char message[LAUNCH_MESSAGE_LENGTH];
} launch_block_t;

// a CRC32 (the zlib / PNG one)
uint32_t launch_crc32(const void* data, uint32_t size);
// the block written at LAUNCH_ABI_ADDRESS (its header filled in)
void launch_put(launch_block_t* block);
// the block at LAUNCH_ABI_ADDRESS copied into 'block' and cleared there; 0 when it's there and sound, -1 otherwise
int launch_take(launch_block_t* block);
// where this program was loaded from (LAUNCH_MEDIUM_*), as far as KOS shows it
uint32_t launch_medium(void);
// where this program was loaded from, by its own raw binary's name ("FRMENU.BIN"): the medium whose copy is the
// program in memory; LAUNCH_MEDIUM_UNKNOWN when none is
uint32_t launch_medium_of(const char* binary);
// a raw binary (objcopy -O binary, linked at 0x8c010000) exec'd: doesn't return unless the file can't be read
int launch_exec(const char* path);
// the same with the block written (launch_put) once the binary is in memory, just before the exec: the block's place
// may be the running program's heap by then
int launch_exec_with(const char* path, launch_block_t* block);
// the emulator's end: the block (its result filled in) written for the menu and the menu program exec'd; returns -1
// only when the menu can't be read
int launch_return_to_menu(launch_block_t* block);

#endif
