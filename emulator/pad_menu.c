/*
 * The game menu's controls page (pad_menu.h). A on a pad button's row waits for the Dreamcast button that's to press it;
 * left and right go through the choices of FrCast's Controls page, none and two buttons for one included. The mappings
 * are read every frame (input_ports.c), so a change works as soon as the menu closes. Only what the player changes is
 * written: FrCast takes back the pads that differ from what it sent. In last/, without LTO (the Makefile): it moves
 * nothing that runs in a game.
 */
#include <kos.h>
#include <stdio.h>
#include <string.h>
#include "pad_menu.h"
#include "frnes.h"

enum { ROW_PLAYER, ROW_A, ROW_B, ROW_SELECT, ROW_START, ROW_TURBO_A, ROW_TURBO_B, ROW_TURBO_RATE, ROW_STICK, ROW_DEFAULTS, ROW_BACK, ROWS };

const char pad_menu_title[] = "        CONTROLS";

static struct {
    uint8_t selected, player;
    // A pressed on a button's row: the next button pressed is the one
    uint8_t waiting;
} page;

// the choices for a pad button, in FrCast's order; Select has them again with the left trigger
static const uint32_t choices[] = { 0, CONT_A, CONT_B, CONT_X, CONT_Y, CONT_C, CONT_Z, CONT_START, CONT_X | CONT_B, CONT_A | CONT_C };
#define CHOICES (sizeof(choices) / sizeof(choices[0]))
// NES Start's (FRNES_START_*)
static const uint32_t starts[] = { CONT_START, CONT_A, CONT_B, CONT_X, CONT_Y, CONT_C, CONT_Z, 0, CONT_X | CONT_B, CONT_A | CONT_C };
#define STARTS (sizeof(starts) / sizeof(starts[0]))

static const uint32_t bits[8] = { CONT_A, CONT_B, CONT_X, CONT_Y, CONT_C, CONT_Z, CONT_START, PAD_MENU_LT };
static const char bit_names[8][6] = { "A", "B", "X", "Y", "C", "Z", "START", "LT" };

static frnes_pad_mapping_t* pad(void) {
    return &frnes_settings.pads[page.player];
}

static int row_is_button(uint32_t row) {
    return (row >= ROW_A) && (row <= ROW_START);
}

// the Dreamcast buttons that press a row's NES button
static uint32_t button_get(uint32_t row) {
    const frnes_pad_mapping_t* p = pad();
    switch (row) {
        case ROW_A: return p -> a_buttons;
        case ROW_B: return p -> b_buttons;
        case ROW_SELECT: return p -> select_buttons | (p -> select_on_left_trigger ? PAD_MENU_LT : 0);
        default: {
            uint32_t start = p -> turbo_rate >> FRNES_START_SHIFT;
            return (start < STARTS) ? starts[start] : CONT_START;
        }
    }
}

static void button_put(uint32_t row, uint32_t mask) {
    frnes_pad_mapping_t* p = pad();
    switch (row) {
        case ROW_A: p -> a_buttons = mask & ~PAD_MENU_LT; break;
        case ROW_B: p -> b_buttons = mask & ~PAD_MENU_LT; break;
        case ROW_SELECT:
            p -> select_buttons = mask & ~PAD_MENU_LT;
            p -> select_on_left_trigger = (mask & PAD_MENU_LT) != 0;
            break;
        default:
            for (uint32_t i = 0; i < STARTS; i++) {
                if (starts[i] == (mask & ~PAD_MENU_LT)) {
                    p -> turbo_rate = (p -> turbo_rate & ((1 << FRNES_START_SHIFT) - 1)) | (i << FRNES_START_SHIFT);
                }
            }
            break;
    }
}

// the chosen row's NES button on this Dreamcast button alone, taken from any other that had it; one left with none gets
// the chosen row's old one, or the first button that presses nothing when that was only the left trigger (Select's alone)
static void button_set(uint32_t mask) {
    uint32_t chosen = page.selected, old = button_get(chosen) & ~(mask | PAD_MENU_LT);
    button_put(chosen, mask);
    for (uint32_t row = ROW_A; row <= ROW_START; row++) {
        uint32_t other = button_get(row);
        if ((row == chosen) || !(other & mask)) {
            continue;
        }
        other &= ~mask;
        button_put(row, other);
        if (!other) {
            uint32_t used = button_get(ROW_A) | button_get(ROW_B) | button_get(ROW_SELECT) | button_get(ROW_START);
            for (uint32_t i = 0; !old && (i < 7); i++) {
                old = (used & bits[i]) ? 0 : bits[i];
            }
            button_put(row, old);
        }
    }
}

static uint32_t step(uint32_t value, uint32_t count, int by) {
    return (value + count + by) % count;
}

// left, right or A on the chosen row
static void change(int by) {
    frnes_pad_mapping_t* p = pad();
    uint32_t row = page.selected;
    switch (row) {
        case ROW_PLAYER:
            page.player = step(page.player, FRNES_PADS, by);
            break;
        case ROW_A:
        case ROW_B:
        case ROW_SELECT:
        case ROW_START: {
            // (Select: the choices, then each with the left trigger)
            uint32_t now = button_get(row), count = (row == ROW_SELECT) ? (2 * CHOICES) : CHOICES, k = 0;
            while ((k < count) && ((choices[k % CHOICES] | ((k >= CHOICES) ? PAD_MENU_LT : 0)) != now)) {
                k++;
            }
            k = (k < count) ? step(k, count, by) : 0;
            button_put(row, choices[k % CHOICES] | ((k >= CHOICES) ? PAD_MENU_LT : 0));
        } break;
        case ROW_TURBO_A:
        case ROW_TURBO_B: {
            uint32_t shift = (row == ROW_TURBO_A) ? 0 : 4, turbo = (p -> turbo_buttons >> shift) & 15;
            turbo = (turbo <= FRNES_TURBO_Z) ? step(turbo, FRNES_TURBO_Z + 1, by) : 0;
            p -> turbo_buttons = (p -> turbo_buttons & (0xf0 >> shift)) | (turbo << shift);
        } break;
        case ROW_TURBO_RATE:
            p -> turbo_rate = (p -> turbo_rate & ~(FRNES_TURBO_RATES - 1)) | step(p -> turbo_rate & (FRNES_TURBO_RATES - 1), FRNES_TURBO_RATES, by);
            break;
        case ROW_STICK:
            p -> analog_dpad = !p -> analog_dpad;
            break;
    }
}

void pad_menu_open(void) {
    memset(&page, 0, sizeof(page));
}

uint32_t pad_menu_rows(void) {
    return ROWS;
}

uint32_t pad_menu_selected(void) {
    return page.selected;
}

void pad_menu_text(uint32_t row, char* line, size_t size) {
    static const char labels[ROWS][12] = { "PLAYER", "BUTTON A", "BUTTON B", "SELECT", "START", "TURBO A", "TURBO B", "TURBO SPEED",
        "STICK MOVES", "DEFAULTS", "BACK" };
    static const char turbos[FRNES_TURBO_Z + 1][4] = { "OFF", "A", "B", "X", "Y", "C", "Z" };
    static const uint8_t rates[FRNES_TURBO_RATES] = { 30, 20, 15, 10 };
    const frnes_pad_mapping_t* p = pad();
    char value[32] = "";
    if (row_is_button(row)) {
        uint32_t mask = button_get(row), n = 0;
        if (page.waiting && (row == page.selected)) {
            snprintf(value, sizeof(value), "PRESS ONE");
        } else if (!mask) {
            snprintf(value, sizeof(value), "NONE");
        } else {
            for (uint32_t i = 0; i < 8; i++) {
                if ((mask & bits[i]) && (n < sizeof(value) - 7)) {
                    n += snprintf(value + n, sizeof(value) - n, "%s%s", n ? "/" : "", bit_names[i]);
                }
            }
        }
    }
    switch (row) {
        case ROW_PLAYER: snprintf(value, sizeof(value), "%d", page.player + 1); break;
        case ROW_TURBO_A:
        case ROW_TURBO_B: {
            uint32_t turbo = (row == ROW_TURBO_A) ? (p -> turbo_buttons & 15) : (p -> turbo_buttons >> 4);
            snprintf(value, sizeof(value), "%s", turbos[(turbo <= FRNES_TURBO_Z) ? turbo : 0]);
        } break;
        case ROW_TURBO_RATE: snprintf(value, sizeof(value), "%d/S", rates[p -> turbo_rate & (FRNES_TURBO_RATES - 1)]); break;
        case ROW_STICK: snprintf(value, sizeof(value), "%s", p -> analog_dpad ? "YES" : "NO"); break;
    }
    snprintf(line, size, value[0] ? "%-12s %s" : "%s", labels[row], value);
}

const char* pad_menu_hint(void) {
    if (page.waiting) {
        return "D PAD: NO CHANGE";
    }
    return row_is_button(page.selected) ? "A: PRESS THE NEW BUTTON" : "";
}

int pad_menu_input(uint32_t pressed) {
    const uint32_t directions = CONT_DPAD_UP | CONT_DPAD_DOWN | CONT_DPAD_LEFT | CONT_DPAD_RIGHT;
    uint32_t row = page.selected;
    if (page.waiting) {
        // (two in the same frame: the first of the list; the left trigger is Select's only)
        for (uint32_t i = 0; i < ((row == ROW_SELECT) ? 8u : 7u); i++) {
            if (pressed & bits[i]) {
                button_set(bits[i]);
                page.waiting = 0;
                return PAD_MENU_STAY;
            }
        }
        page.waiting = !(pressed & directions);
        return PAD_MENU_STAY;
    }
    if (pressed & CONT_DPAD_UP) {
        page.selected = step(row, ROWS, -1);
    } else if (pressed & CONT_DPAD_DOWN) {
        page.selected = step(row, ROWS, 1);
    } else if (pressed & CONT_DPAD_LEFT) {
        change(-1);
    } else if (pressed & CONT_DPAD_RIGHT) {
        change(1);
    } else if (pressed & CONT_START) {
        return PAD_MENU_CLOSE;
    } else if ((pressed & CONT_B) || ((pressed & CONT_A) && (row == ROW_BACK))) {
        return PAD_MENU_BACK;
    } else if (pressed & CONT_A) {
        if (row_is_button(row)) {
            page.waiting = 1;
        } else if (row == ROW_DEFAULTS) {
            // (this player's: buttons, turbo and stick)
            frnes_settings_t defaults;
            frnes_default_settings(&defaults);
            *pad() = defaults.pads[page.player];
        } else {
            change(1);
        }
    }
    return PAD_MENU_STAY;
}
