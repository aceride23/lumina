/**
 * @file lv_tuya_fs_port.c
 * @brief Custom LVGL file system driver bridging to Tuya tkl_fs
 */

#include "lvgl.h"
#include "tkl_fs.h"
#include "tal_api.h"
#include <stdio.h>
#include <string.h>

static void *fs_open(lv_fs_drv_t *drv, const char *path, lv_fs_mode_t mode)
{
    (void)drv;
    const char *tkl_mode;

    if (mode == LV_FS_MODE_WR)
        tkl_mode = "wb";
    else if (mode == LV_FS_MODE_RD)
        tkl_mode = "rb";
    else if (mode == (LV_FS_MODE_WR | LV_FS_MODE_RD))
        tkl_mode = "rb+";
    else
        return NULL;

    /* LVGL path example "S:file.gif", the 'path' argument passed here is "file.gif"
     * Tuya path needs to be "/sdcard/file.gif"
     */
    char full_path[256];
    snprintf(full_path, sizeof(full_path), "/sdcard/%s", path);

    PR_NOTICE("LVGL FS Opening: %s", full_path);
    TUYA_FILE file = tkl_fopen(full_path, tkl_mode);
    if (file == NULL) {
        PR_ERR("Failed to open file: %s", full_path);
    } else {
        PR_NOTICE("File opened successfully: %s", full_path);
    }
    return (void *)file;
}

static lv_fs_res_t fs_close(lv_fs_drv_t *drv, void *file_p)
{
    (void)drv;
    PR_NOTICE("LVGL FS Closing file");
    tkl_fclose((TUYA_FILE)file_p);
    return LV_FS_RES_OK;
}

static lv_fs_res_t fs_read(lv_fs_drv_t *drv, void *file_p, void *buf, uint32_t btr, uint32_t *br)
{
    (void)drv;
    int ret = tkl_fread(buf, (int)btr, (TUYA_FILE)file_p);
    if (ret < 0) {
        *br = 0;
        PR_ERR("LVGL FS Read failed");
        return LV_FS_RES_UNKNOWN;
    }
    *br = (uint32_t)ret;
    PR_DEBUG("LVGL FS Read %u bytes", *br);
    return LV_FS_RES_OK;
}

static lv_fs_res_t fs_write(lv_fs_drv_t *drv, void *file_p, const void *buf, uint32_t btw, uint32_t *bw)
{
    (void)drv;
    int ret = tkl_fwrite((void *)buf, (int)btw, (TUYA_FILE)file_p);
    if (ret < 0) {
        *bw = 0;
        return LV_FS_RES_UNKNOWN;
    }
    *bw = (uint32_t)ret;
    return LV_FS_RES_OK;
}

static lv_fs_res_t fs_seek(lv_fs_drv_t *drv, void *file_p, uint32_t pos, lv_fs_whence_t whence)
{
    (void)drv;
    int tkl_whence;
    switch (whence) {
    case LV_FS_SEEK_SET:
        tkl_whence = SEEK_SET;
        break;
    case LV_FS_SEEK_CUR:
        tkl_whence = SEEK_CUR;
        break;
    case LV_FS_SEEK_END:
        tkl_whence = SEEK_END;
        break;
    default:
        return LV_FS_RES_INV_PARAM;
    }

    PR_DEBUG("LVGL FS Seek to %u (whence %d)", pos, whence);
    if (tkl_fseek((TUYA_FILE)file_p, (int64_t)pos, tkl_whence) != 0) {
        PR_ERR("LVGL FS Seek failed");
        return LV_FS_RES_UNKNOWN;
    }
    return LV_FS_RES_OK;
}

static lv_fs_res_t fs_tell(lv_fs_drv_t *drv, void *file_p, uint32_t *pos_p)
{
    (void)drv;
    int64_t pos = tkl_ftell((TUYA_FILE)file_p);
    if (pos < 0)
        return LV_FS_RES_UNKNOWN;
    *pos_p = (uint32_t)pos;
    return LV_FS_RES_OK;
}

void lv_tuya_fs_init(void)
{
    static lv_fs_drv_t drv;
    lv_fs_drv_init(&drv);

    drv.letter   = 'S';
    drv.open_cb  = fs_open;
    drv.close_cb = fs_close;
    drv.read_cb  = fs_read;
    drv.write_cb = fs_write;
    drv.seek_cb  = fs_seek;
    drv.tell_cb  = fs_tell;

    lv_fs_drv_register(&drv);
    PR_NOTICE("LVGL Tuya FS Driver registered with letter 'S'");
}
