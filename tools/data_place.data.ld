/* tools/simplay/data_ld.py: 326 data units at their offsets modulo 16 kB (cd), each with the sections that share its lines */
. = ALIGN(. - 0x0, 0x4000) + 0x0;
*(.data.stream.lto_priv.0)
. = ALIGN(. - 0x14, 0x4000) + 0x14;
*(.bss.video_frames_submitted)
. = ALIGN(. - 0x138, 0x4000) + 0x138;
*(.bss.text_texture)
. = ALIGN(. - 0x174, 0x4000) + 0x174;
*(.bss.rambo_registers.lto_priv.0)
. = ALIGN(. - 0x1c9, 0x4000) + 0x1c9;
*(.bss.oam_unit.lto_priv.0)
. = ALIGN(. - 0x210, 0x4000) + 0x210;
*(.bss.ppu_frame_count)
. = ALIGN(. - 0x234, 0x4000) + 0x234;
*(.bss.message_frames)
. = ALIGN(. - 0x24b, 0x4000) + 0x24b;
*(.bss.vrc4_swap.lto_priv.0)
. = ALIGN(. - 0x267, 0x4000) + 0x267;
*(.bss.mapper_6000_mode)
. = ALIGN(. - 0x29c, 0x4000) + 0x29c;
*(.data.ppu_sprite_x_line.lto_priv.0)
. = ALIGN(. - 0x2b4, 0x4000) + 0x2b4;
*libc.a:libc_a-impure.o(.data._impure_data)
. = ALIGN(. - 0x3dc, 0x4000) + 0x3dc;
*(.data.mmc3_mirroring.lto_priv.0)
. = ALIGN(. - 0x3de, 0x4000) + 0x3de;
*(.bss.rambo_latch.lto_priv.0)
. = ALIGN(. - 0x435, 0x4000) + 0x435;
*(.bss.ex_sp.lto_priv.0)
. = ALIGN(. - 0x464, 0x4000) + 0x464;
*(.bss.key_setup.1)
. = ALIGN(. - 0x4d4, 0x4000) + 0x4d4;
*(.bss.pulse.lto_priv.0)
*(.bss.mmc5.lto_priv.0)
. = ALIGN(. - 0x59f, 0x4000) + 0x59f;
*(.bss.n163_write_protect.lto_priv.0)
. = ALIGN(. - 0x604, 0x4000) + 0x604;
*(.bss.n163_ram.lto_priv.0)
. = . + 0xc;
*(.bss.tc0690_a12_low_cycle.lto_priv.0)
*(.bss.tc0690_a12.lto_priv.0)
*(.bss.tc0690_enabled.lto_priv.0)
*(.bss.tc0690_latch.lto_priv.0)
*(.bss.tc0690_reload.lto_priv.0)
*(.bss.tc0690_counter.lto_priv.0)
*(.bss.tc0690_jetsons.lto_priv.0)
. = . + 0x2;
*(.bss.tc0690_delay.lto_priv.0)
. = ALIGN(. - 0x6a0, 0x4000) + 0x6a0;
*(.bss.color_line)
. = ALIGN(. - 0x81a, 0x4000) + 0x81a;
*(.bss.n163_counter.lto_priv.0)
. = ALIGN(. - 0x820, 0x4000) + 0x820;
*(.bss.cartridge_mapper_number)
. = ALIGN(. - 0x82c, 0x4000) + 0x82c;
*(.bss.ex_next_event)
. = ALIGN(. - 0x83d, 0x4000) + 0x83d;
*(.bss.rambo_enabled.lto_priv.0)
. = ALIGN(. - 0x840, 0x4000) + 0x840;
*(.bss.mmc5_exram_mode.lto_priv.0)
*(.bss.mmc5_fill_attribute.lto_priv.0)
*(.bss.mmc5_fill_tile.lto_priv.0)
*(.bss.mmc5_in_frame.lto_priv.0)
*(.bss.mmc5_irq_compare.lto_priv.0)
*(.bss.mmc5_irq_enabled.lto_priv.0)
*(.bss.mmc5_irq_pending.lto_priv.0)
*(.bss.mmc5_multiplicand.lto_priv.0)
*(.bss.mmc5_multiplier.lto_priv.0)
*(.bss.mmc5_nametables.lto_priv.0)
*(.bss.mmc5_prg_mode.lto_priv.0)
*(.bss.mmc5_scanline.lto_priv.0)
. = . + 0x1;
*(.bss.mmc6_a001.lto_priv.0)
*(.bss.namco108_select.lto_priv.0)
. = ALIGN(. - 0x850, 0x4000) + 0x850;
*(.bss.oam_bucket)
. = ALIGN(. - 0xfe9, 0x4000) + 0xfe9;
*mapper_boards.o(.bss.board_timer)
. = ALIGN(. - 0x105c, 0x4000) + 0x105c;
*(.bss.apu_length_new_halt)
. = ALIGN(. - 0x1078, 0x4000) + 0x1078;
*(.bss.ppu_mapper_clock_a12_dot)
. = ALIGN(. - 0x1088, 0x4000) + 0x1088;
*(.bss.WRAM)
. = ALIGN(. - 0x10b6, 0x4000) + 0x10b6;
*(.bss.apu_dmc_sample_length)
. = ALIGN(. - 0x1119, 0x4000) + 0x1119;
*(.bss.mmc3_irq_enabled.lto_priv.0)
. = ALIGN(. - 0x1150, 0x4000) + 0x1150;
*(.bss.nametable_pages_valid.lto_priv.0)
. = ALIGN(. - 0x116c, 0x4000) + 0x116c;
*(.bss.apu_frame_irq_read_until)
. = ALIGN(. - 0x11fb, 0x4000) + 0x11fb;
*(.bss.mmc3_irq_reload.lto_priv.0)
. = ALIGN(. - 0x1218, 0x4000) + 0x1218;
*(.bss.mapper_irq_armed)
. = ALIGN(. - 0x12a4, 0x4000) + 0x12a4;
*(.bss.video_vblank_count)
. = ALIGN(. - 0x12a8, 0x4000) + 0x12a8;
*(.bss.rambo_a12_low_cycle.lto_priv.0)
. = ALIGN(. - 0x12e4, 0x4000) + 0x12e4;
*(.bss.VRAM)
. = ALIGN(. - 0x12eb, 0x4000) + 0x12eb;
*(.bss.apu_frame_irq_read_pending)
. = ALIGN(. - 0x1301, 0x4000) + 0x1301;
*(.bss.apu_delays_pending)
. = ALIGN(. - 0x1330, 0x4000) + 0x1330;
*(.data.cpu_io_bus_cycle)
. = ALIGN(. - 0x1350, 0x4000) + 0x1350;
*(.bss.ppu_pattern_offsets.lto_priv.0)
. = ALIGN(. - 0x1760, 0x4000) + 0x1760;
*(.bss.ring.lto_priv.0)
. = ALIGN(. - 0x0, 0x4000) + 0x0;
*(.bss.num_1k_VRAM_pages)
. = . + 0x4;
*(.bss.num_VROM_bytes_allocated)
*(.bss.cartridge_VRAM)
*(.bss.VROM)
*(.bss.ROM)
*(.bss.cartridge_submapper)
. = ALIGN(. - 0x300, 0x4000) + 0x300;
*(.bss.autosave_main_waiting)
*(.bss.autosave_kthread)
*(.bss.vmu_save_yield)
. = ALIGN(. - 0x324, 0x4000) + 0x324;
*(.bss.expansion_ticks.lto_priv.0)
. = ALIGN(. - 0x32c, 0x4000) + 0x32c;
*(.data.mapper_write_fn)
. = ALIGN(. - 0x343, 0x4000) + 0x343;
*(.bss.apu_dmc_buffer_full)
. = ALIGN(. - 0x364, 0x4000) + 0x364;
*(.bss.sprite_attribute.lto_priv.0)
. = ALIGN(. - 0x384, 0x4000) + 0x384;
*(.bss.num_1k_VROM_pages)
. = ALIGN(. - 0x393, 0x4000) + 0x393;
*(.bss.ppu_copy_buffer)
. = ALIGN(. - 0x4f8, 0x4000) + 0x4f8;
*(.data.hud_mode)
. = ALIGN(. - 0x50a, 0x4000) + 0x50a;
*(.bss.dmc_unit.lto_priv.0)
. = ALIGN(. - 0x540, 0x4000) + 0x540;
*(.bss.opaque_line)
. = ALIGN(. - 0x660, 0x4000) + 0x660;
*(.bss.cpu_irq_raise_recent)
. = . + 0x10;
*(.bss.mmc1_chr1.lto_priv.0)
. = . + 0xb;
*(.bss.mmc5_chr_last_b.lto_priv.0)
*(.bss.mmc5_chr_mode.lto_priv.0)
*(.bss.mmc5_chr_upper.lto_priv.0)
. = ALIGN(. - 0x683, 0x4000) + 0x683;
*(.bss.fme7_command.lto_priv.0)
. = ALIGN(. - 0x68c, 0x4000) + 0x68c;
*(.bss.mapper_ext_attributes)
. = ALIGN(. - 0x790, 0x4000) + 0x790;
*(.bss.hud_ring)
. = ALIGN(. - 0x937, 0x4000) + 0x937;
*(.bss.ex_x.lto_priv.0)
. = ALIGN(. - 0x938, 0x4000) + 0x938;
*(.bss.video_picture)
*(.bss.frnes_settings)
*(.bss.num_VRAM_bytes_allocated)
. = . + 0x4;
*(.bss.table.1.lto_priv.0)
*(.bss.table_built.2.lto_priv.0)
. = ALIGN(. - 0xda0, 0x4000) + 0xda0;
*(.bss.record_watchdog_frame)
. = ALIGN(. - 0xe1d, 0x4000) + 0xe1d;
*(.bss.cpu_batch_resync)
. = ALIGN(. - 0xe21, 0x4000) + 0xe21;
*(.bss.cpu_poll_early)
. = ALIGN(. - 0xe40, 0x4000) + 0xe40;
*mapper_boards.o(.bss.n163_halt)
. = . + 0x7;
*mapper_boards.o(.bss.irem77_prg)
*mapper_boards.o(.bss.a53_mirroring)
. = . + 0x2;
*mapper_boards.o(.bss.a53_regs)
*mapper_boards.o(.bss.a53_select)
. = . + 0x1;
*mapper_boards.o(.bss.ss88006_mask)
*mapper_boards.o(.bss.ss88006_counter)
*mapper_boards.o(.bss.ss88006_enabled)
. = . + 0x1;
*mapper_boards.o(.bss.ss88006_reload)
*mapper_boards.o(.bss.ss88006_chr)
*mapper_boards.o(.bss.ss88006_prg)
*mapper_boards.o(.bss.h3001_enabled)
*mapper_boards.o(.bss.h3001_reload)
*mapper_boards.o(.bss.h3001_counter)
*mapper_boards.o(.bss.g101_mode)
*mapper_boards.o(.bss.g101_prg0)
. = . + 0x2;
*mapper_boards.o(.bss.x1_registers)
. = ALIGN(. - 0xe9c, 0x4000) + 0xe9c;
*(.bss.apu_dmc_start_delay)
. = ALIGN(. - 0xea8, 0x4000) + 0xea8;
*(.bss.apu_frame_blocking)
. = ALIGN(. - 0xf00, 0x4000) + 0xf00;
*(.bss.apu_channel_enabled)
. = . + 0xf;
*(.bss.axrom_bank.lto_priv.0)
*(.bss.bandai_irq_enabled.lto_priv.0)
*(.bss.bandai_outer.lto_priv.0)
*(.bss.bandai_prg.lto_priv.0)
*(.bss.bandai_submapper.lto_priv.0)
. = . + 0x4;
*(.bss.camerica_bank.lto_priv.0)
*(.bss.camerica_block.lto_priv.0)
. = ALIGN(. - 0xf47, 0x4000) + 0xf47;
*(.bss.apu_dmc_request_due)
. = ALIGN(. - 0xf6f, 0x4000) + 0xf6f;
*(.bss.mapper_sprite_chr_split)
. = ALIGN(. - 0xf94, 0x4000) + 0xf94;
*(.bss.ppu_oam_generation)
. = ALIGN(. - 0xfbf, 0x4000) + 0xfbf;
*(.bss.cpu_io_bus_value)
. = ALIGN(. - 0x1388, 0x4000) + 0x1388;
*(.bss.synth_cycle.lto_priv.0)
. = ALIGN(. - 0x1399, 0x4000) + 0x1399;
*(.bss.ppu_vbl_suppress.lto_priv.0)
. = ALIGN(. - 0x1473, 0x4000) + 0x1473;
*(.bss.mmc1_count.lto_priv.0)
. = ALIGN(. - 0x1480, 0x4000) + 0x1480;
*(.bss.n163_span_pos.lto_priv.0)
. = . + 0x8;
*sp_stubs.o(.bss.text.0)
*sp_stubs.o(.bss.renames_count)
*sp_stubs.o(.bss.renames_read)
*sp_stubs.o(.bss.renames)
*sp_stubs.o(.bss.gate_windows)
*sp_stubs.o(.bss.gate_read)
*sp_stubs.o(.bss.gate_scenes)
. = ALIGN(. - 0x24b0, 0x4000) + 0x24b0;
*(.bss.next_sprite_zero_on_line.lto_priv.0)
. = ALIGN(. - 0x24d6, 0x4000) + 0x24d6;
*(.bss.mmc3_a12.lto_priv.0)
. = ALIGN(. - 0x24f4, 0x4000) + 0x24f4;
*(.bss.mapper_clock_dot)
. = ALIGN(. - 0x251c, 0x4000) + 0x251c;
*(.bss.sprite_tile.lto_priv.0)
. = ALIGN(. - 0x25bc, 0x4000) + 0x25bc;
*(.bss.ppu_mapper_clocked.lto_priv.0)
. = ALIGN(. - 0x25da, 0x4000) + 0x25da;
*(.bss.prg_ram_written)
. = ALIGN(. - 0x25f0, 0x4000) + 0x25f0;
*(.bss.row_generation)
. = ALIGN(. - 0x2604, 0x4000) + 0x2604;
*(.bss.sprite_x.lto_priv.0)
. = ALIGN(. - 0x2638, 0x4000) + 0x2638;
*(.bss.ppu_sprite_fetched.lto_priv.0)
. = ALIGN(. - 0x2644, 0x4000) + 0x2644;
*(.bss.sprite_count.lto_priv.0)
. = ALIGN(. - 0x2675, 0x4000) + 0x2675;
*(.bss.ppu_line_mode)
. = ALIGN(. - 0x2698, 0x4000) + 0x2698;
*(.data.ppu_output.lto_priv.0)
. = ALIGN(. - 0x26b4, 0x4000) + 0x26b4;
*(.bss.ppu_line_buffer_used.lto_priv.0)
. = ALIGN(. - 0x26cc, 0x4000) + 0x26cc;
*(.bss.sprite_y.lto_priv.0)
. = ALIGN(. - 0x26e0, 0x4000) + 0x26e0;
*(.bss.tile_colors.5)
. = ALIGN(. - 0x36e0, 0x4000) + 0x36e0;
*(.bss.eeprom.lto_priv.0)
. = . + 0x2;
*(.bss.mmc6_ram.lto_priv.0)
. = ALIGN(. - 0x3c00, 0x4000) + 0x3c00;
*(.frnes_hot_rodata)
. = ALIGN(. - 0x3c40, 0x4000) + 0x3c40;
*6502_core.o(.frnes_hot_rodata)
. = ALIGN(. - 0x364, 0x4000) + 0x364;
*(.bss.s5b_volume.lto_priv.0)
. = ALIGN(. - 0x7a0, 0x4000) + 0x7a0;
*(.bss.video_translucent_overlay)
. = . + 0x4;
*(.data.video_vblank_handle)
. = . + 0x8;
*(.bss.mmc5_prg.lto_priv.0)
. = . + 0x3;
*(.bss.bandai_chr.lto_priv.0)
. = . + 0x18;
*(.bss.namco108_registers.lto_priv.0)
. = ALIGN(. - 0x8a0, 0x4000) + 0x8a0;
*(.bss.RAM)
. = . + 0x8;
*(.bss.WRAM_size)
. = ALIGN(. - 0x8e8, 0x4000) + 0x8e8;
*(.bss.mmc2_chr.lto_priv.0)
. = ALIGN(. - 0x93c, 0x4000) + 0x93c;
*(.data.n163.lto_priv.0)
*sp_stubs.o(.data.gate_stride)
*sp_stubs.o(.data.gate_frames)
*sp_stubs.o(.data.gate_from)
*sp_stubs.o(.data.vid_mode)
*sp_stubs.o(.data.vram_next)
. = ALIGN(. - 0xb68, 0x4000) + 0xb68;
*(.bss.ppu_open_bus_frame)
*(.data.pvr_params)
. = ALIGN(. - 0xbc7, 0x4000) + 0xbc7;
*(.bss.strobe_saved_bit2.0)
. = ALIGN(. - 0xbec, 0x4000) + 0xbec;
*(.bss.video_vblank_waiting.lto_priv.0)
. = ALIGN(. - 0xbf8, 0x4000) + 0xbf8;
*(.bss.dmc.lto_priv.0)
*(.bss.mmc5_chr.lto_priv.0)
*(.bss.mmc5_sprite_pages.lto_priv.0)
. = ALIGN(. - 0xc84, 0x4000) + 0xc84;
*(.bss.vrc7_span_pos.lto_priv.0)
. = ALIGN(. - 0xce0, 0x4000) + 0xce0;
*(.bss.tnd_mix.lto_priv.0)
. = ALIGN(. - 0xe7c, 0x4000) + 0xe7c;
*(.bss.cpu_batch_end)
. = ALIGN(. - 0x14d0, 0x4000) + 0x14d0;
*(.bss.nametable_slot_page.lto_priv.0)
. = ALIGN(. - 0x1558, 0x4000) + 0x1558;
*(.bss.key_frame.2)
. = ALIGN(. - 0x160c, 0x4000) + 0x160c;
*(.bss.ppu_oam2_row)
. = ALIGN(. - 0x1660, 0x4000) + 0x1660;
*(.bss.ppu_line_buffer.lto_priv.0)
. = ALIGN(. - 0x1764, 0x4000) + 0x1764;
*(.bss.cpu_cycle_total)
. = ALIGN(. - 0x1796, 0x4000) + 0x1796;
*(.bss.ppu_nmi_raised)
. = ALIGN(. - 0x17a8, 0x4000) + 0x17a8;
*(.bss.apu_frame_counter_cycles)
. = ALIGN(. - 0x1800, 0x4000) + 0x1800;
*(.bss.vrc7_span_length.lto_priv.0)
. = . + 0x4;
*(.bss.fds_reciprocal.lto_priv.0)
*(.bss.n163_reciprocal.lto_priv.0)
. = ALIGN(. - 0x1a58, 0x4000) + 0x1a58;
*(.bss.ex_a.lto_priv.0)
. = ALIGN(. - 0x1a60, 0x4000) + 0x1a60;
*(.bss.sprite_line)
. = ALIGN(. - 0x1bb4, 0x4000) + 0x1bb4;
*(.bss.apu_length)
. = ALIGN(. - 0x1c14, 0x4000) + 0x1c14;
*(.bss.apu_dmc_disable_delay)
. = ALIGN(. - 0x1c30, 0x4000) + 0x1c30;
*(.bss.apu_cycles_to_event)
. = ALIGN(. - 0x1c48, 0x4000) + 0x1c48;
*(.bss.cpu_devices_synced_cycle)
. = ALIGN(. - 0x1c60, 0x4000) + 0x1c60;
*(.bss.cpu_registers)
. = ALIGN(. - 0x1c8e, 0x4000) + 0x1c8e;
*(.bss.mapper_irq_flag)
. = ALIGN(. - 0x1ca4, 0x4000) + 0x1ca4;
*(.bss.ppu_nametable_generation)
. = ALIGN(. - 0x1cd4, 0x4000) + 0x1cd4;
*(.bss.sprite_pattern_low.lto_priv.0)
. = ALIGN(. - 0x1ce4, 0x4000) + 0x1ce4;
*(.bss.ppu_registers)
. = ALIGN(. - 0x1e3e, 0x4000) + 0x1e3e;
*(.bss.bg_shift_attribute_high.lto_priv.0)
. = ALIGN(. - 0x1e5c, 0x4000) + 0x1e5c;
*(.bss.row_pattern)
. = ALIGN(. - 0x1efc, 0x4000) + 0x1efc;
*(.bss.save_indicator_active)
. = ALIGN(. - 0x1f1a, 0x4000) + 0x1f1a;
*(.bss.mmc3_irq_latch.lto_priv.0)
. = ALIGN(. - 0x1f2e, 0x4000) + 0x1f2e;
*(.bss.apu_frame_write_value)
. = ALIGN(. - 0x1f49, 0x4000) + 0x1f49;
*(.bss.apu_frame_counter_mode)
. = ALIGN(. - 0x1f65, 0x4000) + 0x1f65;
*(.bss.apu_dmc_irq_flag)
. = ALIGN(. - 0x1f85, 0x4000) + 0x1f85;
*(.bss.lazy_line_rendered.lto_priv.0)
. = ALIGN(. - 0x1fa0, 0x4000) + 0x1fa0;
*(.bss.ppu_dot.lto_priv.0)
. = ALIGN(. - 0x1fce, 0x4000) + 0x1fce;
*(.bss.apu_dmc_address)
. = ALIGN(. - 0x1fd8, 0x4000) + 0x1fd8;
*(.bss.sample_fraction.lto_priv.0)
. = ALIGN(. - 0x206b, 0x4000) + 0x206b;
*(.bss.mapper_cpu_timer)
. = ALIGN(. - 0x2098, 0x4000) + 0x2098;
*(.bss.cpu_batch_device_event)
. = ALIGN(. - 0x20f4, 0x4000) + 0x20f4;
*(.bss.video_rate_start_us.lto_priv.0)
. = ALIGN(. - 0x213e, 0x4000) + 0x213e;
*(.bss.cpu_internal_bus_value)
. = ALIGN(. - 0x215d, 0x4000) + 0x215d;
*(.bss.cpu_exact_polled)
. = ALIGN(. - 0x2160, 0x4000) + 0x2160;
*(.bss.cpu_cycle_now)
. = ALIGN(. - 0x2164, 0x4000) + 0x2164;
*(.bss.NesHeader)
. = ALIGN(. - 0x2192, 0x4000) + 0x2192;
*(.bss.apu_dmc_rate)
. = ALIGN(. - 0x21af, 0x4000) + 0x21af;
*(.bss.apu_length_pending)
. = ALIGN(. - 0x21c2, 0x4000) + 0x21c2;
*(.bss.apu_dmc_bits_remaining)
. = ALIGN(. - 0x226c, 0x4000) + 0x226c;
*(.bss.mmc6.lto_priv.0)
. = ALIGN(. - 0x227f, 0x4000) + 0x227f;
*(.bss.rambo_prescaler.lto_priv.0)
. = ALIGN(. - 0x22e0, 0x4000) + 0x22e0;
*(.bss.oam_bucket_count)
. = ALIGN(. - 0x2404, 0x4000) + 0x2404;
*(.bss.apu_frame_block_time)
. = ALIGN(. - 0x2418, 0x4000) + 0x2418;
*(.bss.expansion_samples.lto_priv.0)
. = ALIGN(. - 0x242c, 0x4000) + 0x242c;
*(.data.oam_bucket_key)
. = ALIGN(. - 0x2490, 0x4000) + 0x2490;
*(.bss.ppu_scroll_resume_dot)
. = ALIGN(. - 0x2710, 0x4000) + 0x2710;
*libc.a:libc_a-findfp.o(.bss.__sf)
. = ALIGN(. - 0x28e4, 0x4000) + 0x28e4;
*(.bss.vrc7.lto_priv.0)
. = . + 0x1;
*(.bss.vrc2_latch.lto_priv.0)
*(.bss.vrc2_latch_mode.lto_priv.0)
. = ALIGN(. - 0x2b64, 0x4000) + 0x2b64;
*(.bss.fme7_irq_control.lto_priv.0)
. = ALIGN(. - 0x2b9c, 0x4000) + 0x2b9c;
*(.bss.cpu_batch_mapper_only)
. = ALIGN(. - 0x2bc8, 0x4000) + 0x2bc8;
*(.bss.dc_previous_in.lto_priv.0)
. = ALIGN(. - 0x2be1, 0x4000) + 0x2be1;
*mapper_boards.o(.bss.n163_channel)
. = ALIGN(. - 0x2be6, 0x4000) + 0x2be6;
*mapper_boards.o(.bss.board_own_irqs)
. = ALIGN(. - 0x2bec, 0x4000) + 0x2bec;
*(.bss.dc_previous_out.lto_priv.0)
. = ALIGN(. - 0x2c00, 0x4000) + 0x2c00;
*(.bss.colors)
. = ALIGN(. - 0x2c27, 0x4000) + 0x2c27;
*mapper_boards.o(.bss.board_low_unsynced)
. = ALIGN(. - 0x2c44, 0x4000) + 0x2c44;
*(.data.cycles_per_sample_fp.lto_priv.0)
. = ALIGN(. - 0x2c7c, 0x4000) + 0x2c7c;
*(.bss.chr_slot_page)
. = ALIGN(. - 0x2d6a, 0x4000) + 0x2d6a;
*(.bss.mapper_chr_ram_slots)
. = ALIGN(. - 0x2d70, 0x4000) + 0x2d70;
*libc.a:libc_a-impure.o(.data._impure_ptr)
. = ALIGN(. - 0x2dc8, 0x4000) + 0x2dc8;
*(.bss.ppu_evaluate_end_secondary)
. = ALIGN(. - 0x2e24, 0x4000) + 0x2e24;
*(.bss.mmc1_last_write_cycle.lto_priv.0)
. = ALIGN(. - 0x2e48, 0x4000) + 0x2e48;
*(.data.oam2_off_line)
. = ALIGN(. - 0x2e9c, 0x4000) + 0x2e9c;
*(.bss.vrc_irq.lto_priv.0)
*(.bss.mmc5_slot_ram)
. = ALIGN(. - 0x2ee8, 0x4000) + 0x2ee8;
*(.bss.ring_read.lto_priv.0)
. = ALIGN(. - 0x2f6d, 0x4000) + 0x2f6d;
*(.bss.mapper_fetch_hooks)
. = ALIGN(. - 0x2f8c, 0x4000) + 0x2f8c;
*(.bss.lazy_x_value)
. = ALIGN(. - 0x2fa0, 0x4000) + 0x2fa0;
*nsf.o(.bss.~frnes_cold)
*game_menu.o(.bss.~frnes_cold)
*input_ports.o(.bss.~frnes_cold)
. = ALIGN(. - 0x3176, 0x4000) + 0x3176;
*(.bss.bg_next_high.lto_priv.0)
. = ALIGN(. - 0x3180, 0x4000) + 0x3180;
*(.bss.utlb_shadow_pteh.lto_priv.0)
. = ALIGN(. - 0x3290, 0x4000) + 0x3290;
*(.bss.log_tail.lto_priv.0)
. = ALIGN(. - 0x32b2, 0x4000) + 0x32b2;
*(.bss.ppu_chr_alias_slots)
. = ALIGN(. - 0x32d4, 0x4000) + 0x32d4;
*(.bss.frame_open.lto_priv.0)
. = ALIGN(. - 0x3310, 0x4000) + 0x3310;
*libc.a:libc_a-locale.o(.data.__global_locale)
. = ALIGN(. - 0x34c8, 0x4000) + 0x34c8;
*(.bss.ex_prev_need_nmi)
. = ALIGN(. - 0x3500, 0x4000) + 0x3500;
*(.bss.mapper_timer_cycle.lto_priv.0)
. = . + 0x10;
*(.bss.oam2_missed)
*(.bss.oam2_missed_frame)
*(.data.oam2_missed_line)
. = ALIGN(. - 0x3535, 0x4000) + 0x3535;
*(.bss.bg_next_attribute.lto_priv.0)
. = ALIGN(. - 0x353c, 0x4000) + 0x353c;
*(.bss.sequencer_counter.lto_priv.0)
. = ALIGN(. - 0x3550, 0x4000) + 0x3550;
*(.bss.ppu_blank_filled_dot.lto_priv.0)
. = ALIGN(. - 0x3554, 0x4000) + 0x3554;
*(.bss.s5b.lto_priv.0)
. = ALIGN(. - 0x3578, 0x4000) + 0x3578;
*(.bss.ppu_running.lto_priv.0)
. = ALIGN(. - 0x3594, 0x4000) + 0x3594;
*(.bss.num_8k_ROM_pages)
. = ALIGN(. - 0x35ac, 0x4000) + 0x35ac;
*(.bss.ppu_evaluate_overflow_dot)
. = ALIGN(. - 0x35d2, 0x4000) + 0x35d2;
*(.bss.mmc1_control.lto_priv.0)
. = ALIGN(. - 0x35fb, 0x4000) + 0x35fb;
*(.bss.rambo_counter.lto_priv.0)
. = ALIGN(. - 0x3618, 0x4000) + 0x3618;
*(.bss.ppu_bus_frame_count)
. = ALIGN(. - 0x3620, 0x4000) + 0x3620;
*(.bss.apu_dmc_timer)
. = ALIGN(. - 0x3634, 0x4000) + 0x3634;
*(.bss.expansion_timed.lto_priv.0)
. = ALIGN(. - 0x3648, 0x4000) + 0x3648;
*(.bss.ppu_run_end_position.lto_priv.0)
. = ALIGN(. - 0x3661, 0x4000) + 0x3661;
*(.bss.rambo_select.lto_priv.0)
. = ALIGN(. - 0x3668, 0x4000) + 0x3668;
*(.bss.ppu_nmi_dots_after)
. = ALIGN(. - 0x3697, 0x4000) + 0x3697;
*(.bss.mmc3_bank_select.lto_priv.0)
. = ALIGN(. - 0x36a8, 0x4000) + 0x36a8;
*mapper_boards.o(.bss.board_low)
. = ALIGN(. - 0x36d0, 0x4000) + 0x36d0;
*(.bss.ex_cycle)
. = ALIGN(. - 0x36d4, 0x4000) + 0x36d4;
*(.bss.apu_dmc_sample_address)
. = ALIGN(. - 0x36f0, 0x4000) + 0x36f0;
*(.bss.video_crumb_frame)
. = ALIGN(. - 0x370c, 0x4000) + 0x370c;
*(.bss.apu_frame_irq_visible)
. = ALIGN(. - 0x371c, 0x4000) + 0x371c;
*(.bss.vrc4_prg.lto_priv.0)
. = ALIGN(. - 0x373c, 0x4000) + 0x373c;
*(.bss.ROMBANK_MMU_HANDLES)
*(.bss.draw_count)
. = ALIGN(. - 0x3764, 0x4000) + 0x3764;
*(.bss.ppu_evaluate_end_oamaddr)
. = ALIGN(. - 0x3778, 0x4000) + 0x3778;
*(.bss.cpu_nmi_raise_cycle)
. = ALIGN(. - 0x3784, 0x4000) + 0x3784;
*(.bss.oam_unit_page.lto_priv.0)
. = ALIGN(. - 0x3794, 0x4000) + 0x3794;
*(.data.row_key)
. = ALIGN(. - 0x37f1, 0x4000) + 0x37f1;
*(.bss.noise_level.lto_priv.0)
. = ALIGN(. - 0x381c, 0x4000) + 0x381c;
*(.bss.cpu_dma_need_halt)
. = ALIGN(. - 0x382c, 0x4000) + 0x382c;
*(.bss.ppu_scanline.lto_priv.0)
. = ALIGN(. - 0x3840, 0x4000) + 0x3840;
*(.bss.line_start.lto_priv.0)
. = ALIGN(. - 0x388c, 0x4000) + 0x388c;
*(.bss.pulse_level.lto_priv.0)
. = ALIGN(. - 0x38bc, 0x4000) + 0x38bc;
*(.bss.mapper_number.lto_priv.0)
. = ALIGN(. - 0x38c2, 0x4000) + 0x38c2;
*(.bss.bg_shift_pattern_high.lto_priv.0)
. = ALIGN(. - 0x38fc, 0x4000) + 0x38fc;
*(.bss.bg_next_table.lto_priv.0)
. = ALIGN(. - 0x3918, 0x4000) + 0x3918;
*(.bss.bg_next_tile.lto_priv.0)
. = ALIGN(. - 0x3924, 0x4000) + 0x3924;
*(.bss.bg_shift_pattern_low.lto_priv.0)
. = ALIGN(. - 0x393c, 0x4000) + 0x393c;
*(.data.video_pacing)
. = ALIGN(. - 0x3954, 0x4000) + 0x3954;
*(.data.ppu_sprite_fetch_line.lto_priv.0)
. = ALIGN(. - 0x397c, 0x4000) + 0x397c;
*(.bss.ppu_output_sq.lto_priv.0)
. = ALIGN(. - 0x3984, 0x4000) + 0x3984;
*(.bss.triangle.lto_priv.0)
. = ALIGN(. - 0x39b8, 0x4000) + 0x39b8;
*(.bss.mmc3_irq_counter.lto_priv.0)
. = ALIGN(. - 0x3b97, 0x4000) + 0x3b97;
*(.bss.bg_next_low.lto_priv.0)
. = ALIGN(. - 0x3bc5, 0x4000) + 0x3bc5;
*(.bss.sprite_zero_on_line.lto_priv.0)
. = ALIGN(. - 0x3c06, 0x4000) + 0x3c06;
*(.bss.oam_unit_step.lto_priv.0)
. = ALIGN(. - 0x3d44, 0x4000) + 0x3d44;
*mapper_boards.o(.bss.n163_cycle)
. = ALIGN(. - 0x3d80, 0x4000) + 0x3d80;
*(.bss.opll_block.lto_priv.0)
. = ALIGN(. - 0x7a0, 0x4000) + 0x7a0;
*(.bss.chunk.0)
. = ALIGN(. - 0x8a2, 0x4000) + 0x8a2;
*(.bss.sequencer_five_step.lto_priv.0)
. = ALIGN(. - 0x8a6, 0x4000) + 0x8a6;
*(.bss.apu_dmc_loop)
. = ALIGN(. - 0x950, 0x4000) + 0x950;
*(.bss.ring_head)
. = ALIGN(. - 0x954, 0x4000) + 0x954;
*(.bss.ppu_bus_address_hook)
. = ALIGN(. - 0x964, 0x4000) + 0x964;
*(.bss.ex_run_irq)
. = ALIGN(. - 0x969, 0x4000) + 0x969;
*(.bss.mapper_chr_latch)
. = ALIGN(. - 0x990, 0x4000) + 0x990;
*(.bss.apu_frame_write_cycles)
. = ALIGN(. - 0x9b4, 0x4000) + 0x9b4;
*(.bss.ppu_frame_ready.lto_priv.0)
. = ALIGN(. - 0x9c0, 0x4000) + 0x9c0;
*(.bss.ppu_memory_buffer)
. = ALIGN(. - 0x9cc, 0x4000) + 0x9cc;
*(.bss.text_frames)
. = ALIGN(. - 0x9d0, 0x4000) + 0x9d0;
*(.bss.ppu_bit_spread.lto_priv.0)
. = ALIGN(. - 0x1884, 0x4000) + 0x1884;
*(.bss.strobe_cycle.2)
. = ALIGN(. - 0x18aa, 0x4000) + 0x18aa;
*(.bss.apu_frame_irq_flag)
. = ALIGN(. - 0x192d, 0x4000) + 0x192d;
*(.bss.apu_frame_step)
. = ALIGN(. - 0x194c, 0x4000) + 0x194c;
*(.bss.sprite_pattern_high.lto_priv.0)
. = ALIGN(. - 0x1977, 0x4000) + 0x1977;
*(.data.ppu_palette_dirty)
. = ALIGN(. - 0x199b, 0x4000) + 0x199b;
*(.bss.cpu_batch_cut)
. = ALIGN(. - 0x19a0, 0x4000) + 0x19a0;
*(.bss.ppu_pending_dots.lto_priv.0)
. = ALIGN(. - 0x1a64, 0x4000) + 0x1a64;
*(.bss.n163_span_length.lto_priv.0)
. = ALIGN(. - 0x1a78, 0x4000) + 0x1a78;
*(.bss.apu_length_halt)
. = ALIGN(. - 0x1a8c, 0x4000) + 0x1a8c;
*(.bss.cpu_instruction_end)
. = ALIGN(. - 0x1aa2, 0x4000) + 0x1aa2;
*mapper_boards.o(.bss.n163_count)
. = ALIGN(. - 0x1ad0, 0x4000) + 0x1ad0;
*(.bss.apu_synth_tap)
. = ALIGN(. - 0x1ae8, 0x4000) + 0x1ae8;
*(.bss.fpu_spans.lto_priv.0)
. = ALIGN(. - 0x1b08, 0x4000) + 0x1b08;
*(.bss.apu_length_reload)
. = ALIGN(. - 0x1b16, 0x4000) + 0x1b16;
*(.bss.ex_y)
. = ALIGN(. - 0x1e84, 0x4000) + 0x1e84;
*(.bss.n163_nametable.lto_priv.0)
. = ALIGN(. - 0x22ec, 0x4000) + 0x22ec;
*(.bss.textures.lto_priv.0)
. = ALIGN(. - 0x22fc, 0x4000) + 0x22fc;
*(.bss.synth_frame_end.lto_priv.0)
. = ALIGN(. - 0x2314, 0x4000) + 0x2314;
*(.bss.cached_dot.0)
. = ALIGN(. - 0x235c, 0x4000) + 0x235c;
*(.bss.VRAM_pages)
*(.bss.num_8k_WRAM_pages)
. = ALIGN(. - 0x2404, 0x4000) + 0x2404;
*(.bss.oam2_off_frame)
. = ALIGN(. - 0x272c, 0x4000) + 0x272c;
*(.bss.rambo_a12.lto_priv.0)
. = ALIGN(. - 0x27f8, 0x4000) + 0x27f8;
*(.bss.prg_ram_disabled.lto_priv.0)
. = ALIGN(. - 0x2930, 0x4000) + 0x2930;
*(.bss.VROM_MMU_HANDLES)
*(.bss.WRAM_MMU_HANDLES)
*(.bss.currentCRC32)
. = ALIGN(. - 0x2968, 0x4000) + 0x2968;
*(.bss.output_options.lto_priv.0)
. = ALIGN(. - 0x2ac4, 0x4000) + 0x2ac4;
*(.bss.apu_dmc_irq_enable)
. = ALIGN(. - 0x2c84, 0x4000) + 0x2c84;
*(.bss.apu_length_previous)
. = ALIGN(. - 0x2c96, 0x4000) + 0x2c96;
*(.bss.pulse_mix.lto_priv.0)
. = ALIGN(. - 0x2e26, 0x4000) + 0x2e26;
*(.bss.fme7_counter.lto_priv.0)
. = ALIGN(. - 0x2f8c, 0x4000) + 0x2f8c;
*(.bss.log_head.lto_priv.0)
. = ALIGN(. - 0x2fe0, 0x4000) + 0x2fe0;
*(.bss.rambo_reload.lto_priv.0)
. = . + 0x7;
*(.bss.sunsoft3_toggle.lto_priv.0)
*(.bss.sunsoft4_control.lto_priv.0)
*(.bss.vrc3_control.lto_priv.0)
. = . + 0xd;
*(.bss.bandai_counter.lto_priv.0)
*(.bss.bandai_latch.lto_priv.0)
. = ALIGN(. - 0x302c, 0x4000) + 0x302c;
*(.bss.ring_write.lto_priv.0)
. = ALIGN(. - 0x3060, 0x4000) + 0x3060;
*(.data.message_lines)
*(.data.vmu_screen_saving)
. = . + 0x7;
*(.data.battery_backed_cache)
. = ALIGN(. - 0x385c, 0x4000) + 0x385c;
*(.data.ppu_data_read_cycle.0)
. = ALIGN(. - 0x393c, 0x4000) + 0x393c;
*(.bss.message_texture)
. = ALIGN(. - 0x398f, 0x4000) + 0x398f;
*(.bss.next_sprite_count.lto_priv.0)
. = ALIGN(. - 0x3e20, 0x4000) + 0x3e20;
*(.bss.row_table)
. = ALIGN(. - 0x3ec0, 0x4000) + 0x3ec0;
*(.bss.vrc6.lto_priv.0)
. = ALIGN(. - 0x3f80, 0x4000) + 0x3f80;
*(.bss.bg_shift_attribute_low.lto_priv.0)
. = . + 0xe;
*(.bss.sunsoft4_nt.lto_priv.0)
. = . + 0x2;
*(.bss.vrc1_chr.lto_priv.0)
*(.bss.vrc3_counter.lto_priv.0)
*(.bss.vrc3_latch.lto_priv.0)
. = ALIGN(. - 0x3fa8, 0x4000) + 0x3fa8;
*(.bss.lazy_hit_dot.lto_priv.0)
. = ALIGN(. - 0x3fdc, 0x4000) + 0x3fdc;
*(.bss.key_generation.3)
. = ALIGN(. - 0xa1c, 0x4000) + 0xa1c;
*(.bss.PPU_NAMETABLES_MMU_HANDLES)
*sp_stubs.o(.bss.tlb_nb_static)
. = ALIGN(. - 0xa5c, 0x4000) + 0xa5c;
*(.bss.~frnes_cold)
*mapper_boards.o(.bss.~frnes_cold)
*fds.o(.bss.~frnes_cold)
. = ALIGN(. - 0x3066, 0x4000) + 0x3066;
*(.bss.lazy_x_switches.lto_priv.0)
. = ALIGN(. - 0x3094, 0x4000) + 0x3094;
*(.bss.bars_texture)
. = ALIGN(. - 0x30a4, 0x4000) + 0x30a4;
*(.bss.noise.lto_priv.0)
. = ALIGN(. - 0x3140, 0x4000) + 0x3140;
*(.data.ppu_sprite_x_origin.lto_priv.0)
*(.bss.register_buffer)
. = ALIGN(. - 0x319c, 0x4000) + 0x319c;
*(.bss.cpu_nmi_raise_dots)
. = ALIGN(. - 0x31da, 0x4000) + 0x31da;
*(.bss.ex_pc)
. = ALIGN(. - 0x31e3, 0x4000) + 0x31e3;
*(.bss.sequencer_step.lto_priv.0)
. = ALIGN(. - 0x3220, 0x4000) + 0x3220;
*(.bss.secondary)
. = ALIGN(. - 0x3260, 0x4000) + 0x3260;
*(.bss.n163_address.lto_priv.0)
. = ALIGN(. - 0x3266, 0x4000) + 0x3266;
*(.bss.strobe_saved_bit1.1)
. = ALIGN(. - 0x3270, 0x4000) + 0x3270;
*frame_hud_perf.o(.bss.~frnes_cold_hud)
. = ALIGN(. - 0x3335, 0x4000) + 0x3335;
*(.bss.mmc1_shift.lto_priv.0)
. = ALIGN(. - 0x3354, 0x4000) + 0x3354;
*(.bss.mmc3_registers.lto_priv.0)
. = ALIGN(. - 0x3360, 0x4000) + 0x3360;
*(.bss.vrc7_eg_tick.lto_priv.0)
. = ALIGN(. - 0x3374, 0x4000) + 0x3374;
*(.bss.mmc1_prg.lto_priv.0)
. = ALIGN(. - 0x338c, 0x4000) + 0x338c;
*(.bss.vrc_irq_used.lto_priv.0)
. = ALIGN(. - 0x33c0, 0x4000) + 0x33c0;
*(.bss.apu_length_pending_time)
. = ALIGN(. - 0x3462, 0x4000) + 0x3462;
*(.bss.expansion.lto_priv.0)
. = ALIGN(. - 0x3e50, 0x4000) + 0x3e50;
*(.bss.mmc1_chr0.lto_priv.0)
. = ALIGN(. - 0x3e60, 0x4000) + 0x3e60;
*(.bss.oam2_off_dot)
. = ALIGN(. - 0xb38, 0x4000) + 0xb38;
*(.bss.apu_dmc_request_time)
. = ALIGN(. - 0xb50, 0x4000) + 0xb50;
*(.bss.apu_dmc_bytes_remaining)
. = ALIGN(. - 0xba0, 0x4000) + 0xba0;
*(.bss.utlb_shadow_ptel.lto_priv.0)
. = ALIGN(. - 0xce4, 0x4000) + 0xce4;
*(.bss.lazy_x_pixel)
. = ALIGN(. - 0xd14, 0x4000) + 0xd14;
*(.bss.ex_p.lto_priv.0)
. = ALIGN(. - 0xd50, 0x4000) + 0xd50;
*(.bss.ppu_oam_corrupt_rows)
. = ALIGN(. - 0xd54, 0x4000) + 0xd54;
*(.bss.cpu_irq_raise_cycle)
. = ALIGN(. - 0xd66, 0x4000) + 0xd66;
*(.bss.ex_nmi_late)
. = ALIGN(. - 0xe47, 0x4000) + 0xe47;
*(.bss.ex_need_nmi)
. = ALIGN(. - 0xe60, 0x4000) + 0xe60;
*(.data.key_scanline.4)
. = ALIGN(. - 0x2314, 0x4000) + 0x2314;
*(.bss.vrc4_chr.lto_priv.0)
. = ALIGN(. - 0x2405, 0x4000) + 0x2405;
*(.bss.ex_prev_run_irq)
. = ALIGN(. - 0x2968, 0x4000) + 0x2968;
*(.bss.mmc2_latch.lto_priv.0)
. = ALIGN(. - 0x2970, 0x4000) + 0x2970;
*(.bss.work_index.lto_priv.0)
. = ALIGN(. - 0x2978, 0x4000) + 0x2978;
*(.bss.video_measured_hz.lto_priv.0)
. = ALIGN(. - 0x2998, 0x4000) + 0x2998;
*(.bss.message_length)
. = ALIGN(. - 0x319c, 0x4000) + 0x319c;
*(.bss.rambo_cycle_mode.lto_priv.0)
. = ALIGN(. - 0xba8, 0x4000) + 0xba8;
*(.bss.mapper_6000_reads)
. = ALIGN(. - 0xbec, 0x4000) + 0xbec;
*(.bss.apu_synth_muted)
. = ALIGN(. - 0xc10, 0x4000) + 0xc10;
*(.data.finished_index.lto_priv.0)
. = ALIGN(. - 0xc2c, 0x4000) + 0xc2c;
*(.bss.mmc3_a12_low_cycle.lto_priv.0)
. = ALIGN(. - 0xce8, 0x4000) + 0xce8;
*(.bss.dmc_unit_stopped.lto_priv.0)
