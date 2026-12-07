# Native pTOS ILP32 programs using the shared CRT and AES library.
# PTOS provides the shared runtime and caller-owned GEMlib AES bindings.
PTOS ?= ../pTOS
X32_CROSS_COMPILE ?= x86_64-unknown-ptos-elfx32-
X32_CC ?= $(X32_CROSS_COMPILE)gcc
X32_TARGET = $(patsubst %-,%,$(notdir $(X32_CROSS_COMPILE)))
X32_LIBC_BUILD = $(PTOS)/obj/pt-libc-build
X32_LIBC_CRT = $(X32_LIBC_BUILD)/objs/elfcrt0.o
X32_LIBC_DIR = $(X32_LIBC_BUILD)/shared/$(X32_TARGET)
X32_CMPT_DIR = $(X32_LIBC_BUILD)/cmpt/$(X32_TARGET)
X32_CFLAGS = $(STD) $(WARN) -Os -mx32 -ffreestanding \
    -fPIC -fvisibility=hidden -fno-stack-protector -fno-builtin \
    -Isrc/compat -Isrc -Ibuild -I$(GEMLIB) -I$(PTOS)/lib/pt-libc/include -MMD -MP
X32_OBJ = $(patsubst src/%.c,build/x32/%.o,$(LOGIC_SRC) $(GEM_SRC) $(GENERIC_PLATFORM_SRC))
X32_VDI_NAMES = rc_copy rc_grect_to_array v_bar v_clsvwk v_opnvwk v_pline \
    vq_extnd vqt_attributes vr_recfl vro_cpyfm vrt_cpyfm vs_clip vsf_color \
    vsf_interior vsf_style vsf_perimeter vsf_udpat vsl_color vsl_type vsl_width \
    vst_color vst_height vswr_mode vdi_dummy v_gtext v_gtext16n v_hide_c v_show_c \
    vq_mouse vqt_extent vqt_extent16n vqt_fontinfo vqt_name vqt_width \
    vst_alignment vst_font vst_point vst_load_fonts vst_unload_fonts \
    n_vqt_ext_name n_vqt_xfntinfo n_vst_arbpt n_vst_map_mode \
    vsl_ends vst_effects vsm_height vdi_str2array vdi_array2str
X32_VDI_OBJ = $(addprefix build/x32/gemlib/,$(addsuffix .o,$(X32_VDI_NAMES)))
X32_OBJ += build/x32/platform/x32/gdos.o build/x32/platform/x32/events.o
build/x32/platform/x32/gdos.o: X32_CFLAGS += -I$(PTOS)/include

# Use GEMlib's portable C parameter marshalling with libvdi.so.
# Rejected native queries leave GEMlib output arrays untouched, so zero them.
build/x32/gemlib/%.o: $(GEMLIB)/%.c $(GEMLIB_H)
	@mkdir -p $(dir $@)
	$(X32_CC) $(X32_CFLAGS) -ftrivial-auto-var-init=zero -D__NO_INLINE__ -c $< -o $@

.PHONY: x32
x32: build/x32/TYPESHLF.PRG build/x32/TYPESHLF.RSC

build/x32/%.o: src/%.c $(GEMLIB_H) $(VERSION_H)
	@mkdir -p $(dir $@)
	$(X32_CC) $(X32_CFLAGS) -c $< -o $@

build/x32/TYPESHLF.PRG: $(X32_OBJ) $(X32_VDI_OBJ) $(X32_LIBC_CRT) $(X32_LIBC_DIR)/libc.so \
    $(PTOS)/obj/libaes/libaes.so $(PTOS)/obj/libvdi/libvdi.so $(PTOS)/obj/gemlib/libgem.a
	$(X32_CC) -mx32 -nostdlib -no-pie \
	    -Wl,--hash-style=sysv,-z,now,-z,noexecstack,-e,_start \
	    -Wl,--dynamic-linker,/GEMSYS/LIB/X32/LD.SO,-Ttext-segment=0x400000 \
	    $(X32_LIBC_CRT) $(X32_OBJ) $(X32_VDI_OBJ) $(PTOS)/obj/gemlib/libgem.a \
	    -L$(PTOS)/obj/libaes -laes -L$(PTOS)/obj/libvdi -lvdi -L$(X32_LIBC_DIR) -lc \
	    -Wl,-rpath-link,$(X32_CMPT_DIR):$(PTOS)/obj/libvdi:$(PTOS)/obj/ldso -lgcc -o $@

-include $(X32_OBJ:.o=.d) $(X32_VDI_OBJ:.o=.d)
