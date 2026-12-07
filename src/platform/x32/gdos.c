/* GEMlib uses a legacy trap for these two queries on m68k. */
#include <libvdi_driver.h>

long vq_vgdos(void)
{
    return vdi_gdos();
}

short vq_gdos(void)
{
    return vdi_gdos() != -2;
}
