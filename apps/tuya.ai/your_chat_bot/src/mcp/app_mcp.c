/**
 * @file app_mcp.c
 * @brief app_mcp module is used to
 * @version 0.1
 * @copyright Copyright (c) 2021-2025 Tuya Inc. All Rights Reserved.
 */

#include "app_mcp.h"

#if defined(ENABLE_EX_MODULE_CAMERA) && (ENABLE_EX_MODULE_CAMERA == 1)
#include "app_camera.h"
#endif

#if defined(ENABLE_CHAT_DISPLAY2) && (ENABLE_CHAT_DISPLAY2 == 1)
#include "app_display.h"
#include "lang_config.h"
#endif

#include "tal_api.h"
#include "cJSON.h"

#include "ai_audio.h"
#include "wukong_ai_mcp_server.h"
#include <stdint.h>

/***********************************************************
************************macro define************************
***********************************************************/

/***********************************************************
***********************typedef define***********************
***********************************************************/

/***********************************************************
********************function declaration********************
***********************************************************/

/***********************************************************
***********************variable define**********************
***********************************************************/

/***********************************************************
***********************function define**********************
***********************************************************/
static OPERATE_RET __get_device_info(const MCP_PROPERTY_LIST_T *properties, MCP_RETURN_VALUE_T *ret_val,
                                     void *user_data)
{
    OPERATE_RET rt = OPRT_OK;

    cJSON *json = cJSON_CreateObject();
    TUYA_CHECK_NULL_RETURN(json, OPRT_CR_CJSON_ERR);

    cJSON_AddStringToObject(json, "model", PROJECT_NAME);
    cJSON_AddStringToObject(json, "firmwareVersion", PROJECT_VERSION);

    wukong_mcp_return_value_set_json(ret_val, json);

    return rt;
}

// __set_volume
static OPERATE_RET __set_volume(const MCP_PROPERTY_LIST_T *properties, MCP_RETURN_VALUE_T *ret_val, void *user_data)
{
    int volume = 50; // default volume

    // Parse properties to get volume
    for (int i = 0; i < properties->count; i++) {
        MCP_PROPERTY_T *prop = properties->properties[i];
        if (strcmp(prop->name, "volume") == 0 && prop->type == MCP_PROPERTY_TYPE_INTEGER) {
            volume = prop->default_val.int_val;
            break;
        }
    }

    // FIXME: Implement actual volume setting logic here
    ai_audio_set_volume(volume);
    PR_DEBUG("MCP set volume to %d", volume);

#if defined(ENABLE_CHAT_DISPLAY2) && (ENABLE_CHAT_DISPLAY2 == 1)
    char volume_msg[36] = {0};
    snprintf(volume_msg, sizeof(volume_msg), "%s %d (MCP)", SYSTEM_MSG_VOLUME, volume);
    app_display_send_msg(TY_DISPLAY_TP_SYSTEM_MSG, (uint8_t *)volume_msg, strlen(volume_msg));
#endif

    // Set return value
    wukong_mcp_return_value_set_bool(ret_val, TRUE);

    return OPRT_OK;
}

#if defined(ENABLE_EX_MODULE_CAMERA) && (ENABLE_EX_MODULE_CAMERA == 1)
static OPERATE_RET __take_photo(const MCP_PROPERTY_LIST_T *properties, MCP_RETURN_VALUE_T *ret_val, void *user_data)
{
    OPERATE_RET rt = OPRT_OK;

    uint8_t *image_data     = NULL;
    uint32_t image_data_len = 0;

    TUYA_CALL_ERR_RETURN(app_camera_jpeg_capture(&image_data, &image_data_len, 3 * 1000));
    rt = wukong_mcp_return_value_set_image(ret_val, MCP_IMAGE_MIME_TYPE_JPEG, image_data, image_data_len);

    return rt;
}
#endif

// // ========== LUMINA MCP TOOL IMPLEMENTATIONS ==========

// /**
//  * @brief Lumina Memory Capture Tool
//  * Captures audio from microphone and sends to Python MCP server for ingestion
//  */
// static OPERATE_RET __lumina_capture_memory(const MCP_PROPERTY_LIST_T *properties, MCP_RETURN_VALUE_T *ret_val,
//                                            void *user_data)
// {
//     OPERATE_RET rt               = OPRT_OK;
//     int         duration_seconds = 10; // default

//     // Parse duration parameter
//     for (int i = 0; i < properties->count; i++) {
//         MCP_PROPERTY_T *prop = properties->properties[i];
//         if (strcmp(prop->name, "duration_seconds") == 0 && prop->type == MCP_PROPERTY_TYPE_INTEGER) {
//             duration_seconds = prop->default_val.int_val;
//             break;
//         }
//     }

//     PR_DEBUG("Lumina: Capturing memory for %d seconds", duration_seconds);

// #if defined(ENABLE_CHAT_DISPLAY2) && (ENABLE_CHAT_DISPLAY2 == 1)
//     char msg[64] = {0};
//     snprintf(msg, sizeof(msg), "Recording memory... %ds", duration_seconds);
//     app_display_send_msg(TY_DISPLAY_TP_SYSTEM_MSG, (uint8_t *)msg, strlen(msg));
// #endif

//     // TODO: Implement actual audio capture
//     // 1. Start audio recording using ai_audio module
//     // 2. Record for duration_seconds
//     // 3. Save to temporary file
//     // 4. Send file path to Python MCP server via HTTP/MQTT
//     // 5. Python server will call ingest_memory tool
//     // 6. Return response from server

//     // For now, return a placeholder response
//     cJSON *json = cJSON_CreateObject();
//     TUYA_CHECK_NULL_RETURN(json, OPRT_CR_CJSON_ERR);

//     cJSON_AddBoolToObject(json, "success", TRUE);
//     cJSON_AddStringToObject(json, "status", "Audio capture initiated");
//     cJSON_AddNumberToObject(json, "duration_seconds", duration_seconds);
//     cJSON_AddStringToObject(json, "note", "Full implementation requires Python MCP server connection");

//     wukong_mcp_return_value_set_json(ret_val, json);

//     return rt;
// }

// /**
//  * @brief Lumina Memory Playback Tool
//  * Retrieves a memory from Python server and plays it back
//  */
// static OPERATE_RET __lumina_playback_memory(const MCP_PROPERTY_LIST_T *properties, MCP_RETURN_VALUE_T *ret_val,
//                                             void *user_data)
// {
//     OPERATE_RET rt                  = OPRT_OK;
//     char        mode[32]            = "random_boost";
//     float       sentiment_threshold = 0.7f;
//     int         days_ago            = 365;

//     // Parse parameters
//     for (int i = 0; i < properties->count; i++) {
//         MCP_PROPERTY_T *prop = properties->properties[i];

//         if (strcmp(prop->name, "mode") == 0 && prop->type == MCP_PROPERTY_TYPE_STRING) {
//             strncpy(mode, prop->default_val.str_val, sizeof(mode) - 1);
//         } else if (strcmp(prop->name, "sentiment_threshold") == 0 && prop->type == MCP_PROPERTY_TYPE_FLOAT) {
//             sentiment_threshold = prop->default_val.float_val;
//         } else if (strcmp(prop->name, "days_ago") == 0 && prop->type == MCP_PROPERTY_TYPE_INTEGER) {
//             days_ago = prop->default_val.int_val;
//         }
//     }

//     PR_DEBUG("Lumina: Retrieving memory (mode=%s, threshold=%.2f, days_ago=%d)", mode, sentiment_threshold,
//     days_ago);

// #if defined(ENABLE_CHAT_DISPLAY2) && (ENABLE_CHAT_DISPLAY2 == 1)
//     char msg[64] = {0};
//     snprintf(msg, sizeof(msg), "Retrieving memory...");
//     app_display_send_msg(TY_DISPLAY_TP_SYSTEM_MSG, (uint8_t *)msg, strlen(msg));
// #endif

//     // TODO: Implement actual memory retrieval
//     // 1. Send request to Python MCP server with mode, threshold, days_ago
//     // 2. Python server calls retrieve_memory tool
//     // 3. Receive audio file path/URL from server
//     // 4. Download audio file if needed
//     // 5. Play audio using ai_audio module
//     // 6. Trigger LED animations based on sentiment
//     // 7. Return memory metadata

//     // For now, return a placeholder response
//     cJSON *json = cJSON_CreateObject();
//     TUYA_CHECK_NULL_RETURN(json, OPRT_CR_CJSON_ERR);

//     cJSON_AddBoolToObject(json, "success", TRUE);
//     cJSON_AddStringToObject(json, "mode", mode);
//     cJSON_AddNumberToObject(json, "sentiment_threshold", sentiment_threshold);
//     cJSON_AddNumberToObject(json, "days_ago", days_ago);
//     cJSON_AddStringToObject(json, "note", "Full implementation requires Python MCP server connection");

//     wukong_mcp_return_value_set_json(ret_val, json);

//     return rt;
// }

// /**
//  * @brief Lumina Analytics Tool
//  * Gets joy metrics and insights from Python server
//  */
// static OPERATE_RET __lumina_get_analytics(const MCP_PROPERTY_LIST_T *properties, MCP_RETURN_VALUE_T *ret_val,
//                                           void *user_data)
// {
//     OPERATE_RET rt              = OPRT_OK;
//     char        time_period[32] = "last_month";

//     // Parse time_period parameter
//     for (int i = 0; i < properties->count; i++) {
//         MCP_PROPERTY_T *prop = properties->properties[i];
//         if (strcmp(prop->name, "time_period") == 0 && prop->type == MCP_PROPERTY_TYPE_STRING) {
//             strncpy(time_period, prop->default_val.str_val, sizeof(time_period) - 1);
//             break;
//         }
//     }

//     PR_DEBUG("Lumina: Getting analytics for %s", time_period);

//     // TODO: Implement actual analytics retrieval
//     // 1. Send request to Python MCP server with time_period
//     // 2. Python server calls get_joy_metrics tool
//     // 3. Receive analytics data (total memories, avg sentiment, patterns, insights)
//     // 4. Display on screen if available
//     // 5. Return analytics data

//     // For now, return a placeholder response
//     cJSON *json = cJSON_CreateObject();
//     TUYA_CHECK_NULL_RETURN(json, OPRT_CR_CJSON_ERR);

//     cJSON_AddBoolToObject(json, "success", TRUE);
//     cJSON_AddStringToObject(json, "time_period", time_period);
//     cJSON_AddNumberToObject(json, "total_memories", 0);
//     cJSON_AddStringToObject(json, "note", "Full implementation requires Python MCP server connection");

//     wukong_mcp_return_value_set_json(ret_val, json);

//     return rt;
// }

static OPERATE_RET __app_mcp_init(void *data)
{
    OPERATE_RET rt = OPRT_OK;

    wukong_mcp_server_init("Tuya MCP Server", "1.0");

    // device.info.get tool
    TUYA_CALL_ERR_GOTO(WUKONG_MCP_TOOL_ADD("device.info.get",
                                           "Get device information such as model, and firmware version.",
                                           __get_device_info, NULL),
                       __ERR);

#if defined(ENABLE_EX_MODULE_CAMERA) && (ENABLE_EX_MODULE_CAMERA == 1)
    // device.camera.take_photo tool
    TUYA_CALL_ERR_GOTO(
        WUKONG_MCP_TOOL_ADD("device.camera.take_photo",
                            "Activates the device's camera to capture one or more photos.\n"
                            "Parameters:\n"
                            "- count (int): Number of photos to capture (1-10).\n"
                            "Response:\n"
                            "- Returns the captured photos encoded in Base64 format.",
                            __take_photo, NULL, MCP_PROP_STR("question", "The question prompting the photo capture."),
                            MCP_PROP_INT_DEF_RANGE("count", "Number of photos to capture (1-10).", 1, 1, 10)),
        __ERR);
#endif

    // device.audio.volume_set
    TUYA_CALL_ERR_GOTO(WUKONG_MCP_TOOL_ADD("device.audio.volume_set",
                                           "Sets the device's volume level.\n"
                                           "Parameters:\n"
                                           "- volume (int): The volume level to set (0-100).\n"
                                           "Response:\n"
                                           "- Returns true if the volume was set successfully.",
                                           __set_volume, NULL,
                                           MCP_PROP_INT_RANGE("volume", "The volume level to set (0-100).", 0, 100)),
                       __ERR);

    // // ========== LUMINA MCP TOOLS ==========

    // // lumina.memory.capture - Capture and ingest a voice memory
    // TUYA_CALL_ERR_GOTO(
    //     WUKONG_MCP_TOOL_ADD("lumina.memory.capture",
    //                         "Captures audio from the microphone and sends it to the Lumina server for processing.\\n"
    //                         "The server will transcribe the audio, analyze sentiment, and store it as a memory.\\n"
    //                         "Parameters:\\n"
    //                         "- duration_seconds (int): How long to record (1-120 seconds).\\n"
    //                         "Response:\\n"
    //                         "- Returns memory_id, sentiment_score, and context_tags.",
    //                         __lumina_capture_memory, NULL,
    //                         MCP_PROP_INT_DEF_RANGE("duration_seconds", "Recording duration in seconds", 10, 1, 120)),
    //     __ERR);

    // // lumina.memory.playback - Retrieve and play a memory
    // TUYA_CALL_ERR_GOTO(
    //     WUKONG_MCP_TOOL_ADD(
    //         "lumina.memory.playback",
    //         "Retrieves a memory from the Lumina server and plays it back.\\n"
    //         "Parameters:\\n"
    //         "- mode (string): 'random_boost' (happy memory), 'time_travel' (anniversary), or 'recency' (latest).\\n"
    //         "- sentiment_threshold (float): Minimum happiness score (0.0-1.0), default 0.7.\\n"
    //         "- days_ago (int): For time_travel mode, how many days back.\\n"
    //         "Response:\\n"
    //         "- Plays the audio and returns memory metadata.",
    //         __lumina_playback_memory, NULL,
    //         MCP_PROP_STR_DEF("mode", "Retrieval mode: random_boost, time_travel, or recency", "random_boost"),
    //         MCP_PROP_FLOAT_DEF_RANGE("sentiment_threshold", "Minimum happiness score", 0.7, 0.0, 1.0),
    //         MCP_PROP_INT_DEF("days_ago", "For time_travel: days in the past", 365)),
    //     __ERR);

    // // lumina.analytics.get - Get joy metrics and insights
    // TUYA_CALL_ERR_GOTO(
    //     WUKONG_MCP_TOOL_ADD("lumina.analytics.get",
    //                         "Retrieves analytics about your happiness patterns.\\n"
    //                         "Parameters:\\n"
    //                         "- time_period (string): 'last_week', 'last_month', 'last_year', or 'all_time'.\\n"
    //                         "Response:\\n"
    //                         "- Returns total memories, average sentiment, peak happiness patterns, and insights.",
    //                         __lumina_get_analytics, NULL,
    //                         MCP_PROP_STR_DEF("time_period", "Time period for analytics", "last_month")),
    //     __ERR);

    // PR_DEBUG("app_mcp_init success (with Lumina tools)");
    return rt;

__ERR:
    app_mcp_deinit();
    return rt;
}

OPERATE_RET app_mcp_init(void)
{
    return tal_event_subscribe(EVENT_MQTT_CONNECTED, "app_mcp_init", __app_mcp_init, SUBSCRIBE_TYPE_ONETIME);
}

/**
 * @brief Trigger memory retrieval via shake detection
 *
 * This function simulates a voice input of "[SHAKE_DETECTED]" to the chatbot.
 * The Lumina MCP character will handle this in SCENARIO 1 (Anchor Mode) and
 * retrieve a comforting memory to play on the speaker.
 */
OPERATE_RET app_mcp_trigger_shake_memory(void)
{
    PR_NOTICE("🫙 Shake detected - triggering memory retrieval");

#if defined(ENABLE_CHAT_DISPLAY2) && (ENABLE_CHAT_DISPLAY2 == 1)
    // Show visual feedback - yellow overlay to indicate shake detected
    const char *gif_file = "nyan_cat.bin";
    app_display_send_msg(TY_DISPLAY_TP_GIF_OVERLAY, (uint8_t *)gif_file, strlen(gif_file));

    // Also show system message
    const char *msg = "Shake detected! Listening...";
    app_display_send_msg(TY_DISPLAY_TP_SYSTEM_MSG, (uint8_t *)msg, strlen(msg));
#endif

    // Trigger the AI audio system (simulates wakeup)
    // The chatbot will process "[SHAKE_DETECTED]" as text input
    // Lumina MCP character will handle it and retrieve a memory
    ai_audio_set_wakeup();

    PR_DEBUG("Memory retrieval triggered via shake");

    return OPRT_OK;
}

OPERATE_RET app_mcp_deinit(void)
{
    wukong_mcp_server_destroy();
    PR_DEBUG("APP MCP deinit success");
    return OPRT_OK;
}
