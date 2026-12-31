#ifndef __PAD_MENU_H
#define __PAD_MENU_H

/*
 * The game menu's controls page (pad_menu.c): the pads' mappings (frnes_settings.pads) changed in a game, laid out as
 * FrPCE's. FrCast gets them back with the rest of the settings, and keeps them.
 */
#include <stddef.h>
#include <stdint.h>

// the triggers, beside KOS's CONT_* bits (game_menu.c's menu_buttons)
#define PAD_MENU_LT (1u << 30)
#define PAD_MENU_RT (1u << 31)

// the page's name, centred with spaces (here, so game_menu.c's strings, among the emulator's, don't grow)
#define PAD_MENU_TITLE_INDENT 8
extern const char pad_menu_title[];

void pad_menu_open(void);
// the rows, the chosen one, a row's text, and the line under them
uint32_t pad_menu_rows(void);
uint32_t pad_menu_selected(void);
void pad_menu_text(uint32_t row, char* line, size_t size);
const char* pad_menu_hint(void);
// the buttons just pressed on any controller
enum { PAD_MENU_STAY, PAD_MENU_BACK, PAD_MENU_CLOSE };
int pad_menu_input(uint32_t pressed);

#endif
