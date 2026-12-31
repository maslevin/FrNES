/**
 * FrNES - chain_main.c
 *
 * By Matt Slevinsky (maslevin)
 *
 * FRNES.BIN (make chain), the program FrCast (the Fr-series menu program, FRMENU.BIN) exec's for an NES / Famicom Disk
 * System game, as FrSNES's and FrGB's chain_main.c: it takes the launch block (launch_abi.h, shared by every
 * Fr-emulator), plays the block's game with the block's settings (frnes.h's frnes_chain_settings_t), writes the result
 * into the block and exec's FrCast back. No menus, fonts or romdisk: FrCast is the menu, and the heap is the game's.
 * Started without a valid block (by hand, a stale one) it goes straight back to the menu program it can find.
 *
 * What FrNES 1.0.0's own menus did with their options (its frontend/frontend.c and options.c), this does with the
 * blob. Built without LTO (load-time code: kept out of the emulator's hot code).
 */
#include <kos.h>
#include <string.h>
#include <stdio.h>
#include "frnes.h"
#include "input.h"
#include "mapper.h"
#include "apu_synth.h"
#include "vmu_save.h"
#include "state.h"
#include "movie.h"
#include <stdlib.h>
#include <strings.h>
#include "cartridge.h"
#include "sd_card.h"
#include "launch_abi.h"
#include "zip.h"

// (the VMUs: battery saves and save states, as the menus' build)
KOS_INIT_FLAGS(INIT_DEFAULT | INIT_VMU);

// (on the heap: .bss is laid out for the emulator, tools/bss_order)
static launch_block_t* block;
static frnes_chain_settings_t chain;

// the blob's palette and Game Genie codes, which main.c asks for (player_main.c's are NULL)
const uint16_t* frnes_palette(void) {
    return chain.palette;
}

const char (*frnes_cheats(void))[9] {
    return (const char (*)[9])chain.cheats;
}

// the menu program to go back to without a block: wherever one is
static const char* menu_fallback(void) {
    static const char* const where[] = { "/pc/FRMENU.BIN", "/cd/FRMENU.BIN", "/sd/FrCast/FRMENU.BIN" };
    for (unsigned i = 0; i < sizeof(where) / sizeof(where[0]); i++) {
        file_t f = fs_open(where[i], O_RDONLY);
        if (f != FILEHND_INVALID) {
            fs_close(f);
            return where[i];
        }
    }
    return where[0];
}

static int port_nes(int port) {
    int code = chain.plug[port] & 7;
    return (code == FRNES_PLUG_OWN) ? port : (((code >= 1) && (code <= 4)) ? code - 1 : -1);
}

static int port_device(int port) {
    return (chain.plug[port] >> FRNES_DEVICE_SHIFT) & 3;
}

// a controller (or mouse) in Dreamcast port 'port' now
static int port_plugged(int port) {
    maple_device_t* device = maple_enum_dev(port, 0);
    return (device != NULL) && (device -> info.functions & (MAPLE_FUNC_CONTROLLER | MAPLE_FUNC_MOUSE));
}

static int port_mouse(int port) {
    maple_device_t* device = maple_enum_dev(port, 0);
    return (device != NULL) && (device -> info.functions & MAPLE_FUNC_MOUSE);
}

// the .frm files in a directory (a recording's folder: the new one is the file that wasn't there before the game,
// movie.c's <CRC32>_<n>.frm with the first n free); a malloc'd list of names, each \0-ended, and their count
static char* frm_list(const char* directory, int* count) {
    *count = 0;
    file_t d = fs_open(directory, O_RDONLY | O_DIR);
    if (d == FILEHND_INVALID) {
        return NULL;
    }
    size_t used = 0, size = 1024;
    char* names = malloc(size);
    const dirent_t* entry;
    while (names && ((entry = fs_readdir(d)) != NULL)) {
        size_t length = strlen(entry -> name);
        if ((length < 5) || strcasecmp(entry -> name + length - 4, ".frm")) {
            continue;
        }
        if (used + length + 1 > size) {
            char* bigger = realloc(names, size * 2);
            if (bigger == NULL) {
                break;
            }
            names = bigger;
            size *= 2;
        }
        memcpy(names + used, entry -> name, length + 1);
        used += length + 1;
        (*count)++;
    }
    fs_close(d);
    return names;
}

static int frm_listed(const char* names, int count, const char* name) {
    for (int i = 0; i < count; i++, names += strlen(names) + 1) {
        if (!strcasecmp(names, name)) {
            return 1;
        }
    }
    return 0;
}

// the recording made into 'directory': the .frm there now that 'before' didn't have, into 'path'; 0 when there's one
static int frm_new(const char* directory, const char* before, int before_count, char* path, size_t size) {
    int count;
    char* names = frm_list(directory, &count);
    int found = 0;
    const char* name = names;
    for (int i = 0; (i < count) && !found; i++, name += strlen(name) + 1) {
        size_t d = strlen(directory), n = strlen(name);
        if (!frm_listed(before, before_count, name) && (d + 1 + n < size)) {
            memcpy(path, directory, d);
            path[d] = '/';
            memcpy(path + d + 1, name, n + 1);
            found = 1;
        }
    }
    free(names);
    return found ? 0 : -1;
}

// the ports, devices, four players, light gun and sound, from the blob
static void input_to_core(void) {
    int moved = 0, plugged[FRNES_PADS];
    for (int port = 0; port < FRNES_PADS; port++) {
        plugged[port] = port_plugged(port);
        moved |= plugged[port] && !port_mouse(port) && (port_nes(port) != port);
    }
    for (int nes = 0; nes < FRNES_PADS; nes++) {
        uint8_t source = moved ? INPUT_SOURCE_NONE : INPUT_SOURCE_AUTO;
        uint8_t device = INPUT_DEVICE_AUTO;
        for (int port = 0; port < FRNES_PADS; port++) {
            if (plugged[port] && !port_mouse(port) && (port_nes(port) == nes)) {
                device = port_device(port);
                source = (moved || (device == FRNES_DEVICE_ZAPPER) || (device == FRNES_DEVICE_PADDLE)) ? port : INPUT_SOURCE_AUTO;
            }
        }
        input_set_port_source(nes, source);
        if (nes < 2) {
            input_set_port_device(nes, device);
        }
    }
    // (the paddle is NES port 2's whichever NES port it plugs into; a mouse set to Zapper is NES port 2's Zapper)
    for (int port = 0; port < FRNES_PADS; port++) {
        int device = port_device(port);
        if (plugged[port] && ((device == FRNES_DEVICE_PADDLE) || (port_mouse(port) && (device == FRNES_DEVICE_ZAPPER)))) {
            input_set_port_source(1, port);
            input_set_port_device(1, device);
            break;
        }
    }
    // (a port set to plug into nothing isn't used at all)
    uint8_t disabled = 0;
    for (int port = 0; port < FRNES_PADS; port++) {
        disabled |= ((port_nes(port) < 0) && !port_mouse(port)) ? (1 << port) : 0;
    }
    input_set_ports_disabled(disabled);
    input_set_four_score(chain.four_score);
    int set = chain.gun_x_scale != 0;
    zapper_gun_set_calibration(set ? chain.gun_x_scale : FRNES_GUN_X_SCALE, set ? chain.gun_x_offset : FRNES_GUN_X_OFFSET,
        set ? chain.gun_y_scale : FRNES_GUN_Y_SCALE, set ? chain.gun_y_offset : FRNES_GUN_Y_OFFSET, chain.gun_hide_reticle);
    // (a value past the last, from a later version: off / standard)
    apu_synth_set_sound_filter((chain.sound_filter <= APU_SYNTH_FILTER_FAMICOM) ? chain.sound_filter : APU_SYNTH_FILTER_OFF);
    apu_synth_set_sound_enabled(!chain.sound_off);
    apu_synth_set_sound_quality((chain.sound_quality <= APU_SYNTH_QUALITY_HIGH) ? chain.sound_quality : APU_SYNTH_QUALITY_STANDARD);
}

// the blob with the default settings (a block without one, or of another size)
static void chain_defaults(void) {
    memset(&chain, 0, sizeof(chain));
    frnes_default_settings(&chain.emulator);
    chain.version = FRNES_CHAIN_VERSION;
}

// why a game didn't start, as far as its file shows, for the menu's dialog (asked with the SD card still mounted; FrCast
// shows a message's first 47 characters over its list: the reason first)
static void failure_reason(const char* path, char* message, size_t size) {
    snprintf(message, size, "The game couldn't be started.");
    uint8_t header[16];
    file_t f = fs_open(path, O_RDONLY);
    if (f == FILEHND_INVALID) {
        snprintf(message, size, "The file couldn't be opened.");
        return;
    }
    ssize_t got = fs_read(f, header, sizeof(header));
    uint32_t file_size = fs_total(f);
    fs_close(f);
    const char* extension = strrchr(path, '.');
    if (extension == NULL) {
        return;
    }
    if (!strcasecmp(extension, ".fds")) {
        snprintf(message, size, "Check that disksys.rom (the FDS BIOS) is there.");
    } else if (!strcasecmp(extension, ".nes")) {
        // (the loader's own rules: the board, the sizes, a truncated file)
        const char* why = NULL;
        if ((got != (ssize_t)sizeof(header)) || memcmp(header, "NES\x1a", 4)) {
            snprintf(message, size, "It doesn't have an iNES header.");
        } else if ((frnes_rom_support(header, file_size, 0, &why) == FRNES_ROM_UNSUPPORTED) && why) {
            snprintf(message, size, "%s.", why);
        }
    }
}

// a BizHawk movie (.bk2) as the .frm frnes_run_movie plays, on KOS's RAM disk (gone when the menu is
// exec'd: no fs_unlink, which would be new to the LTO link, see the Makefile's movie_bk2.o), for the game at rom_path (its
// file read here for the CRC32 the .frm names, and let go before the game loads): 0, or -1 and why
#define MOVIE_FRM_TEMP "/ram/movie.frm"
static int is_bk2(const char* path) {
    const char* extension = strrchr(path, '.');
    return extension && !strcasecmp(extension, ".bk2");
}

static int bk2_convert(const char* bk2, const char* rom_path, char* message, size_t size) {
    uint8_t* rom = NULL;
    uint32_t rom_size = 0;
    if (zip_is(rom_path)) {
        rom = zip_load(rom_path, &rom_size);
    } else {
        file_t f = fs_open(rom_path, O_RDONLY);
        if (f != FILEHND_INVALID) {
            rom_size = fs_total(f);
            rom = malloc(rom_size ? rom_size : 1);
            if (rom && (fs_read(f, rom, rom_size) != (ssize_t)rom_size)) {
                free(rom);
                rom = NULL;
            }
            fs_close(f);
        }
    }
    if (rom == NULL) {
        snprintf(message, size, "The game couldn't be read.");
        return -1;
    }
    uint32_t crc = movie_bk2_rom_crc32(rom, rom_size);
    free(rom);
    char sha1[48];
    if (movie_bk2_to_frm(bk2, crc, MOVIE_FRM_TEMP, sha1, sizeof(sha1)) != 0) {
        snprintf(message, size, "Movie: %s.", movie_bk2_why());
        return -1;
    }
    return 0;
}

int main(int argc, char** argv) {
    (void)argc;
    (void)argv;
    // (first: the block, before anything big allocates; it sits under the top of RAM)
    block = malloc(sizeof(*block));
    int have = block ? launch_take(block) : -1;
    printf("FrNES " FRNES_VERSION " (chained)%s, %lu ms after its start\n", have == 0 ? "" : ": no launch block",
        (unsigned long)(timer_us_gettime64() / 1000));
    if (block == NULL) {
        return 1;
    }
    chain_defaults();
    if ((have != 0) || (block -> direction != LAUNCH_TO_EMULATOR)) {
        memset(block, 0, sizeof(*block));
        snprintf(block -> return_binary, sizeof(block -> return_binary), "%s", menu_fallback());
        block -> result = -1;
        snprintf(block -> message, sizeof(block -> message), "The emulator was started without a game.");
        launch_return_to_menu(block);
        return 1;
    }
    if (block -> emulator_settings_size == sizeof(frnes_chain_settings_t)) {
        memcpy(&chain, block -> emulator_settings, sizeof(chain));
    } else if (block -> emulator_settings_size) {
        printf("FrNES emulator: the block's settings are %lu bytes, not %u: the defaults\n",
            (unsigned long)block -> emulator_settings_size, (unsigned)sizeof(frnes_chain_settings_t));
    }
    const char* movie = (block -> action == LAUNCH_PLAY_MOVIE) ? block -> aux_path : NULL;
    const char* record = (block -> action == LAUNCH_RECORD) ? block -> aux_path : NULL;
    // (none under a movie: it plays the game as it was recorded)
    if (movie || record) {
        memset(chain.cheats, 0, sizeof(chain.cheats));
    }
    for (int i = 0; i < FRNES_CHEATS; i++) {
        chain.cheats[i][8] = '\0';
    }
    // (options saved before the Zapper speed have 0 there; NES port 2's device is the ports' now)
    if ((chain.emulator.zapper_speed < FRNES_ZAPPER_SPEED_MIN) || (chain.emulator.zapper_speed > FRNES_ZAPPER_SPEED_MAX)) {
        chain.emulator.zapper_speed = FRNES_ZAPPER_SPEED_DEFAULT;
    }
    chain.emulator.port2_device = 0;
    frnes_settings = chain.emulator;

    // (the SD card: FrNES's saves, states and movies are in /sd/FrNES; mounted when there is one)
    int sd = sd_card_mount();
    // (the recording's saves on the core's save thread put the card's cache on the card after each one)
    autosave_file_sync = sd ? sd_card_sync : NULL;

    zapper_set_sensitivity(frnes_settings.zapper_speed);
    input_to_core();
    battery_set_place(chain.battery_place);
    vmu_save_choose(chain.battery_vmu, chain.state_vmu);
    state_set_flip_hotkey(chain.flip_disk_hotkey);

    printf("FrNES emulator: %s%s%s%s%s\n", block -> path, movie ? ", movie " : "", movie ? movie : "",
        record ? ", recording into " : "", record ? record : "");
    // (a recording's folder as it was: the new movie is the file the game adds; movie.c makes the folder)
    int before_count = 0;
    char* before = record ? frm_list(record, &before_count) : NULL;
    currentCRC32 = 0;
    // (a file bigger than the heap holds twice, as zip.c's ZIP_GAME_MAX: refused here, before the loader's malloc of
    // the whole file fails; a zip's entry is checked in zip.c)
    struct stat file_stat;
    int too_big = !zip_is(block -> path) && (fs_stat(block -> path, &file_stat, 0) == 0) && (file_stat.st_size > ZIP_GAME_MAX);
    if (too_big) {
        printf("FrNES emulator: [%s] is %li bytes, %u at most\n", block -> path, (long)file_stat.st_size, ZIP_GAME_MAX);
    }
    char failure[LAUNCH_MESSAGE_LENGTH] = "";
    int bk2 = movie && !too_big && is_bk2(movie);
    int unplayable = bk2 && (bk2_convert(movie, block -> path, failure, sizeof(failure)) != 0);
    int result = (too_big || unplayable) ? -1 : frnes_run_movie(block -> path, bk2 ? MOVIE_FRM_TEMP : movie, record);
    if (result != 0) {
        printf("FrNES emulator: unable to start [%s]\n", block -> path);
    }
    if (unplayable) {
        printf("FrNES emulator: %s\n", failure);
    } else if ((result != 0) && !too_big) {
        failure_reason(block -> path, failure, sizeof(failure));
        printf("FrNES emulator: %s\n", failure);
    }

    char recorded_path[LAUNCH_MESSAGE_LENGTH];
    const char* recorded = (record && (result == 0) &&
        (frm_new(record, before, before_count, recorded_path, sizeof(recorded_path)) == 0)) ? recorded_path : NULL;
    free(before);
    // (everything the game wrote on the card on it, the card let go, before the menu takes over)
    if (sd) {
        sd_card_sync();
        sd_card_unmount();
    }
    block -> result = result;
    block -> status = (sd ? LAUNCH_STATUS_SD_WRITTEN : 0) | (recorded ? LAUNCH_STATUS_RECORDED : 0);
    // (the ROM's CRC32 as FrNES's movies have it: cartridge.c's, of the image after its iNES header)
    block -> content_id = (result == 0) ? currentCRC32 : 0;
    if (recorded) {
        snprintf(block -> message, sizeof(block -> message), "%.127s", recorded);
    } else if (too_big) {
        snprintf(block -> message, sizeof(block -> message), "The game is too big for FrNES (6 MB at most).");
    } else if (result != 0) {
        snprintf(block -> message, sizeof(block -> message), "%s", failure);
    } else {
        block -> message[0] = '\0';
    }
    // (the settings as the game left them: the game menu's picture and filtering, the frame display)
    chain.emulator = frnes_settings;
    block -> emulator_settings_size = sizeof(frnes_chain_settings_t);
    memcpy(block -> emulator_settings, &chain, sizeof(chain));
    block -> direction = LAUNCH_TO_MENU;
    launch_return_to_menu(block);
    // (the menu program couldn't be read: the fallback's, else stop here)
    snprintf(block -> return_binary, sizeof(block -> return_binary), "%s", menu_fallback());
    launch_return_to_menu(block);
    return 1;
}
