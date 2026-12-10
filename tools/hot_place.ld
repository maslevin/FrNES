/* tools/simplay/joint_opt.py: 150 code sections at their offsets modulo 16 kB (from simplay.map, 5400 s, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/smb_1_1/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/1943_stage1/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/mm3_needle/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/g2b/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/pinbot/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/cv3intro/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/lagrange/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/mappykids/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/feg/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/punchout/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/radracer2/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/radracer/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/rm6/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/zelda2/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/bttf/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/alien/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/cod/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/kirby/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/ng2/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/nwc/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/gimmick/t, /Users/maslevin/Documents/Projects/numechanix/perf_runs/frnes_place/traces/rollingthunder/t) */
FRNES_HOT_SLOTS_LOOSE = DEFINED(FRNES_HOT_SLOTS_LOOSE) ? FRNES_HOT_SLOTS_LOOSE : 0;
. = ALIGN(. - 0xe8, 0x4000) + 0xe8;
*(.text.unlikely.cpu_boundary_poll)
. = ALIGN(. - 0x19c, 0x4000) + 0x19c;
*(.text.cpu_cycles_to_next_event)
. = ALIGN(. - 0x304, 0x4000) + 0x304;
*(.text.hooked_expand_tiles)
. = ALIGN(. - 0x534, 0x4000) + 0x534;
*mapper_boards.o(.text.board_write)
. = ALIGN(. - 0x3320, 0x4000) + 0x3320;
*(.text.hot.c_bank)
. = ALIGN(. - 0x347c, 0x4000) + 0x347c;
*(.text.unlikely.ex_abs_indexed.constprop.0)
. = ALIGN(. - 0x3524, 0x4000) + 0x3524;
*(.text.apu_run_events)
. = ALIGN(. - 0xf4, 0x4000) + 0xf4;
*mapper_boards.o(.text.board_cycles_to_fire)
. = ALIGN(. - 0xd0c, 0x4000) + 0xd0c;
*mapper_boards.o(.text.board_n163_halted)
. = ALIGN(. - 0xd38, 0x4000) + 0xd38;
*(.text.~frnes_board)
. = ALIGN(. - 0x100, 0x4000) + 0x100;
__frnes_hud_0 = .;
*(.text.hot.3_sync_ppu_status)
__frnes_hud_0_end = .;
. = ALIGN(. - 0x2b4, 0x4000) + 0x2b4;
__frnes_hud_1 = .;
*(.text.hot.5_mmc3_bus_address)
__frnes_hud_1_end = .;
. = ALIGN(. - 0x584, 0x4000) + 0x584;
*(.text.unlikely.ex_rmw)
. = ALIGN(. - 0x814, 0x4000) + 0x814;
*mapper_mmc3_sync.o(.text.hot.c_write_sync_mmc3)
. = ALIGN(. - 0x910, 0x4000) + 0x910;
*frame_hud_perf.o(.text.~frnes_cold_hud)
. = ALIGN(. - 0xd44, 0x4000) + 0xd44;
__frnes_hud_2 = .;
*(.text.ppu_prerender_oam.lto_priv.0)
__frnes_hud_2_end = .;
. = ALIGN(. - 0xdd4, 0x4000) + 0xdd4;
*(.text.cpu_irq_update_line)
. = ALIGN(. - 0xe00, 0x4000) + 0xe00;
*(.text.hot.9_write)
. = ALIGN(. - 0x1e84, 0x4000) + 0x1e84;
*libc.a:libc_a-fflush.o(.text._fflush_r)
. = ALIGN(. - 0x1fe8, 0x4000) + 0x1fe8;
*(.text.unlikely.ppu_output_line.constprop.0)
. = ALIGN(. - 0x2078, 0x4000) + 0x2078;
*(.text.unlikely.vrc7_write)
. = ALIGN(. - 0x2408, 0x4000) + 0x2408;
*libgcc.a:_ctzsi2.o(.text)
. = ALIGN(. - 0x257c, 0x4000) + 0x257c;
*libc.a:libc_a-fvwrite.o(.text.__sfvwrite_r)
. = ALIGN(. - 0x2904, 0x4000) + 0x2904;
*libc.a:libc_a-mprec.o(.text.__d2b)
. = ALIGN(. - 0x2aa0, 0x4000) + 0x2aa0;
__frnes_hud_3 = .;
*(.text.hot.4_render)
__frnes_hud_3_end = .;
. = ALIGN(. - 0x3598, 0x4000) + 0x3598;
*(.text.video_frame_begin)
. = ALIGN(. - 0x3978, 0x4000) + 0x3978;
*libc.a:libc_a-localeconv.o(.text._localeconv_r)
. = ALIGN(. - 0x39f4, 0x4000) + 0x39f4;
*libc.a:libc_a-mprec.o(.text._Balloc)
. = ALIGN(. - 0x3b18, 0x4000) + 0x3b18;
*libc.a:libc_a-memset.o(.text)
. = ALIGN(. - 0x3d00, 0x4000) + 0x3d00;
*(.text.hot.zz_main)
. = ALIGN(. - 0x180, 0x4000) + 0x180;
*(.text.sequencer_clock.lto_priv.0)
. = ALIGN(. - 0x270, 0x4000) + 0x270;
*(.text.hot.exact_plan)
. = ALIGN(. - 0x760, 0x4000) + 0x760;
__frnes_hud_4 = .;
*(.text.hot.5_mmc3_zz_cycles_to_far_clock)
__frnes_hud_4_end = .;
. = ALIGN(. - 0x968, 0x4000) + 0x968;
*libc.a:libc_a-memmove.o(.text.memmove)
. = ALIGN(. - 0xac0, 0x4000) + 0xac0;
*(.text.unlikely.n163_write)
. = ALIGN(. - 0xe5c, 0x4000) + 0xe5c;
*(.text.apu_synth_log_write)
. = ALIGN(. - 0xed4, 0x4000) + 0xed4;
*(.text.mmc1_apply)
. = ALIGN(. - 0x1164, 0x4000) + 0x1164;
__frnes_hud_5 = .;
*(.text.hot.5_mmc3_apply_prg)
__frnes_hud_5_end = .;
. = ALIGN(. - 0x1380, 0x4000) + 0x1380;
*(.text.mmc3_update_armed)
. = ALIGN(. - 0x1554, 0x4000) + 0x1554;
*(.text.unlikely.ex_ind_y.constprop.0)
. = ALIGN(. - 0x15d4, 0x4000) + 0x15d4;
*(.text.unlikely.mapper_clocks_to_irq)
. = ALIGN(. - 0x16a8, 0x4000) + 0x16a8;
*(.text.cnrom_write)
. = ALIGN(. - 0x1798, 0x4000) + 0x1798;
*(.text.video_crumb.lto_priv.0)
. = ALIGN(. - 0x1800, 0x4000) + 0x1800;
__frnes_hud_6 = .;
*(.text.hot.3_sync)
__frnes_hud_6_end = .;
. = ALIGN(. - 0x25b4, 0x4000) + 0x25b4;
*(.text.unlikely.ppu_rendering_bus_address)
. = ALIGN(. - 0x287c, 0x4000) + 0x287c;
*(.text.hooked_fetch_sprite)
. = ALIGN(. - 0x2b64, 0x4000) + 0x2b64;
*(.text.hooked_rendering_dot)
. = ALIGN(. - 0x35bc, 0x4000) + 0x35bc;
*(.text.update_levels.lto_priv.0)
. = ALIGN(. - 0x3a00, 0x4000) + 0x3a00;
__frnes_hud_7 = .;
*(.text.hot.5_evaluate)
__frnes_hud_7_end = .;
. = ALIGN(. - 0x3d9c, 0x4000) + 0x3d9c;
*(.text.unlikely.ppu_poll_reject_reset.isra.0)
. = ALIGN(. - 0x3ea4, 0x4000) + 0x3ea4;
*(.text.quarter_frame)
. = ALIGN(. - 0x1d8, 0x4000) + 0x1d8;
*(.text.map_nametables.lto_priv.0)
. = ALIGN(. - 0x38c, 0x4000) + 0x38c;
*(.text.hot.c_write_sync)
. = ALIGN(. - 0x5b8, 0x4000) + 0x5b8;
*(.text.mmc1_apply_prg)
. = ALIGN(. - 0x860, 0x4000) + 0x860;
*(.text.hot.8_read_status)
. = ALIGN(. - 0x950, 0x4000) + 0x950;
*libm.a:libm_a-sf_floor.o(.text.floorf)
. = ALIGN(. - 0xacc, 0x4000) + 0xacc;
*(.text.video_vblank.lto_priv.0)
. = ALIGN(. - 0xbb8, 0x4000) + 0xbb8;
*(.text.hot.exact_process_dma)
. = ALIGN(. - 0x16c0, 0x4000) + 0x16c0;
__frnes_hud_8 = .;
*(.text.hot.6_fetch)
__frnes_hud_8_end = .;
. = ALIGN(. - 0x18e0, 0x4000) + 0x18e0;
*(.text.vrc4_write)
. = ALIGN(. - 0x1be0, 0x4000) + 0x1be0;
*6502_core.o(.text.hot.1_core)
. = ALIGN(. - 0x1d8, 0x4000) + 0x1d8;
*libc.a:libc_a-strlen.o(.text)
. = ALIGN(. - 0x208, 0x4000) + 0x208;
*libgcc.a:_div_table.o(.text)
. = ALIGN(. - 0x694, 0x4000) + 0x694;
*(.text.unlikely.ppu_status_stable_update)
. = ALIGN(. - 0x880, 0x4000) + 0x880;
*libc.a:libc_a-memcpy.o(.text)
. = ALIGN(. - 0xae0, 0x4000) + 0xae0;
*(.text.dmc_clock.lto_priv.0)
. = ALIGN(. - 0xc20, 0x4000) + 0xc20;
*(.text.unlikely.ex_interrupt)
. = ALIGN(. - 0xf8c, 0x4000) + 0xf8c;
__frnes_hud_9 = .;
*(.text.ppu_restore_line_start)
__frnes_hud_9_end = .;
. = ALIGN(. - 0x11a0, 0x4000) + 0x11a0;
*(.text.mmc1_write)
. = ALIGN(. - 0x1800, 0x4000) + 0x1800;
*libc.a:libc_a-mprec.o(.text.__lo0bits)
. = ALIGN(. - 0x19d8, 0x4000) + 0x19d8;
__frnes_hud_10 = .;
*(.text.ppu_data_increment)
__frnes_hud_10_end = .;
. = ALIGN(. - 0x1a98, 0x4000) + 0x1a98;
*libc.a:libc_a-dtoa.o(.text._dtoa_r)
. = ALIGN(. - 0x2c20, 0x4000) + 0x2c20;
*(.text.unlikely.ex_fetch_word)
. = ALIGN(. - 0x2c9c, 0x4000) + 0x2c9c;
*mapper_boards.o(.text.nwc_apply)
. = ALIGN(. - 0x2fa0, 0x4000) + 0x2fa0;
*6502_core.o(.text.cpu_cold)
. = ALIGN(. - 0x3b0, 0x4000) + 0x3b0;
*(.text.apu_update_next_event.lto_priv.0)
. = ALIGN(. - 0x760, 0x4000) + 0x760;
*(.text.hot.timer_cpu_run)
. = ALIGN(. - 0xfa4, 0x4000) + 0xfa4;
*libgcc.a:floatundisf.o(.text)
. = ALIGN(. - 0x1230, 0x4000) + 0x1230;
*(.text.hot.8_read)
. = ALIGN(. - 0x19e0, 0x4000) + 0x19e0;
*libgcc.a:_udivdi3.o(.text)
. = ALIGN(. - 0x1c4c, 0x4000) + 0x1c4c;
*(.text.half_frame)
. = ALIGN(. - 0x1dc0, 0x4000) + 0x1dc0;
*libc.a:libc_a-vfprintf.o(.text._vfprintf_r)
. = ALIGN(. - 0x778, 0x4000) + 0x778;
__frnes_hud_11 = .;
*(.text.ppu_evaluate_to)
__frnes_hud_11_end = .;
. = ALIGN(. - 0xb2c, 0x4000) + 0xb2c;
*(.text.unlikely.ppu_rendering_switched)
. = ALIGN(. - 0x10bc, 0x4000) + 0x10bc;
*mapper_boards.o(.text.board_cpu_run)
. = ALIGN(. - 0x2588, 0x4000) + 0x2588;
__frnes_hud_12 = .;
*(.text.hot.timer_expansion_run)
__frnes_hud_12_end = .;
. = ALIGN(. - 0x2b9c, 0x4000) + 0x2b9c;
*(.text.unlikely.ex_read_op)
. = ALIGN(. - 0x2cc0, 0x4000) + 0x2cc0;
*(.text.hot.2_run)
. = ALIGN(. - 0x2e84, 0x4000) + 0x2e84;
*(.text.unlikely.ppu_mapper_clocks_resumed)
. = ALIGN(. - 0x2ee0, 0x4000) + 0x2ee0;
*(.text.hot.exact_fallback)
. = ALIGN(. - 0xb8c, 0x4000) + 0xb8c;
*(.text.unlikely.ex_bus_write)
. = ALIGN(. - 0xc38, 0x4000) + 0xc38;
*(.text.frame_hud_draw)
. = ALIGN(. - 0x1280, 0x4000) + 0x1280;
*libgcc.a:_udiv_qrnnd_16.o(.text)
. = ALIGN(. - 0x13a0, 0x4000) + 0x13a0;
*(.text.ppu_replay_switches)
. = ALIGN(. - 0x17a8, 0x4000) + 0x17a8;
*(.text.vrc7_channel_update)
. = ALIGN(. - 0x1b24, 0x4000) + 0x1b24;
*(.text.unlikely.ex_zp_indexed)
. = ALIGN(. - 0x1c5c, 0x4000) + 0x1c5c;
__frnes_hud_13 = .;
*(.text.hot.timer_vrc7_envelope)
__frnes_hud_13_end = .;
. = ALIGN(. - 0x1f2c, 0x4000) + 0x1f2c;
__frnes_hud_14 = .;
*(.text.hot.3_sync_ppu_sync)
__frnes_hud_14_end = .;
. = ALIGN(. - 0x21d4, 0x4000) + 0x21d4;
*(.text.mmc3_write)
. = ALIGN(. - 0x25e8, 0x4000) + 0x25e8;
__frnes_hud_15 = .;
*(.text.hot.5_mmc3_ppu_clock)
__frnes_hud_15_end = .;
. = ALIGN(. - 0x2bfc, 0x4000) + 0x2bfc;
*(.text.video_frame_end)
. = ALIGN(. - 0x3148, 0x4000) + 0x3148;
*(.text.unlikely.ex_read)
. = ALIGN(. - 0x32d0, 0x4000) + 0x32d0;
*(.text.unlikely.ex_adc)
. = ALIGN(. - 0x3340, 0x4000) + 0x3340;
*(.text.unlikely.apu_read_status)
. = ALIGN(. - 0x3620, 0x4000) + 0x3620;
*(.text.~frnes_cold_hud)
. = ALIGN(. - 0xb90, 0x4000) + 0xb90;
*(.text.dma_read)
. = ALIGN(. - 0x1580, 0x4000) + 0x1580;
*libgcc.a:floatundidf.o(.text)
. = ALIGN(. - 0x1b2c, 0x4000) + 0x1b2c;
*libgcc.a:unorddf2.o(.text)
. = ALIGN(. - 0x1d04, 0x4000) + 0x1d04;
*(.text.hot.timer_cycles_to_event)
. = ALIGN(. - 0x1ff8, 0x4000) + 0x1ff8;
*mapper_boards.o(.text.board_n163_sync)
. = ALIGN(. - 0x2690, 0x4000) + 0x2690;
*(.text.vrc_irq_write_control)
. = ALIGN(. - 0x2c00, 0x4000) + 0x2c00;
*(.text.unlikely.ex_branch)
. = ALIGN(. - 0x2d40, 0x4000) + 0x2d40;
*(.text.stream_callback)
. = ALIGN(. - 0x2fac, 0x4000) + 0x2fac;
__frnes_hud_16 = .;
*(.text.ppu_rendering_dot.lto_priv.0)
__frnes_hud_16_end = .;
. = ALIGN(. - 0x15b4, 0x4000) + 0x15b4;
*(.text.vrc_irq_acknowledge)
. = ALIGN(. - 0x1d40, 0x4000) + 0x1d40;
__frnes_hud_17 = .;
*(.text.hot.7_row)
__frnes_hud_17_end = .;
. = ALIGN(. - 0x2110, 0x4000) + 0x2110;
*(.text.unlikely.ppu_poll_skip)
. = ALIGN(. - 0x269c, 0x4000) + 0x269c;
*(.text.apu_dmc_dma_done)
. = ALIGN(. - 0x2c04, 0x4000) + 0x2c04;
*(.text.unlikely.ex_interrupt_tail)
. = ALIGN(. - 0x302c, 0x4000) + 0x302c;
*(.text.ppu_render_line_switches)
. = ALIGN(. - 0x1dcc, 0x4000) + 0x1dcc;
*(.text.apply_write.lto_priv.0)
. = ALIGN(. - 0x26bc, 0x4000) + 0x26bc;
*(.text.chr_slot_map.lto_priv.0)
. = ALIGN(. - 0x2ca0, 0x4000) + 0x2ca0;
*(.text.unlikely.n163_output_fpu)
. = ALIGN(. - 0x3050, 0x4000) + 0x3050;
*(.text.apu_synth_poll)
. = ALIGN(. - 0x314c, 0x4000) + 0x314c;
*libc.a:libc_a-mprec.o(.text._Bfree)
. = ALIGN(. - 0x3164, 0x4000) + 0x3164;
__frnes_hud_18 = .;
*(.text.ppu_dot_cpu_cycle)
__frnes_hud_18_end = .;
. = ALIGN(. - 0x3228, 0x4000) + 0x3228;
*(.text.vrc4_apply_prg)
. = ALIGN(. - 0x3380, 0x4000) + 0x3380;
__frnes_hud_19 = .;
*(.text.hot.5_mmc3_apply_chr)
__frnes_hud_19_end = .;
. = ALIGN(. - 0x3648, 0x4000) + 0x3648;
*libc.a:libc_a-printf.o(.text.printf)
. = ALIGN(. - 0x2140, 0x4000) + 0x2140;
__frnes_hud_20 = .;
*(.text.ppu_sync_lazy_write)
__frnes_hud_20_end = .;
. = ALIGN(. - 0x2304, 0x4000) + 0x2304;
*(.text.unlikely.apu_synth_frame_options.lto_priv.0)
. = ALIGN(. - 0x2140, 0x4000) + 0x2140;
__frnes_hud_21 = .;
*(.text.hot.timer_vrc7_span_fill)
__frnes_hud_21_end = .;
. = ALIGN(. - 0x3050, 0x4000) + 0x3050;
*(.text.~frnes_cold)
. = ALIGN(. - 0x21ec, 0x4000) + 0x21ec;
*(.text.set_ppu_nametable_mirroring)
. = ALIGN(. - 0x226c, 0x4000) + 0x226c;
__frnes_hud_22 = .;
*(.text.hot.3_sync_ppu_status_race)
__frnes_hud_22_end = .;
. = ALIGN(. - 0x2700, 0x4000) + 0x2700;
*libgcc.a:_clzsi2.o(.text)
. = ALIGN(. - 0x3058, 0x4000) + 0x3058;
*libc.a:libc_a-fflush.o(.text.__sflush_r)
. = ALIGN(. - 0x31c4, 0x4000) + 0x31c4;
*libc.a:libc_a-sprint_r.o(.text.__sprint_r)
. = ALIGN(. - 0x3248, 0x4000) + 0x3248;
*(.text.hooked_prefetch_tile.lto_priv.0)
. = ALIGN(. - 0x3394, 0x4000) + 0x3394;
*(.text.unlikely.ex_end_cycle)
. = ALIGN(. - 0x22bc, 0x4000) + 0x22bc;
*(.text.cpu_sync_devices_io)
. = ALIGN(. - 0x3174, 0x4000) + 0x3174;
*libc.a:libc_a-stdio.o(.text.__swrite)
. = ALIGN(. - 0x3270, 0x4000) + 0x3270;
__frnes_hud_23 = .;
*(.text.hot.5_mmc3_cycles_to_clock)
__frnes_hud_23_end = .;
. = ALIGN(. - 0x3414, 0x4000) + 0x3414;
*(.text.unlikely.ppu_mapper_prerender_8x16.lto_priv.0)
. = ALIGN(. - 0x318c, 0x4000) + 0x318c;
*(.text.uxrom_write)
. = ALIGN(. - 0x32dc, 0x4000) + 0x32dc;
*(.text.hooked_prerender_fetches.lto_priv.0)
. = ALIGN(. - 0x31b8, 0x4000) + 0x31b8;
*(.text.vrc6_write)
. = ALIGN(. - 0x31c0, 0x4000) + 0x31c0;
*libgcc.a:_umoddi3.o(.text)
. = ALIGN(. - 0x32e4, 0x4000) + 0x32e4;
*libc.a:libc_a-memchr.o(.text.memchr)
. = ALIGN(. - 0x32f0, 0x4000) + 0x32f0;
*(.text.mmc3_set_chr)
*(SORT_BY_NAME(.text.hot.*))
