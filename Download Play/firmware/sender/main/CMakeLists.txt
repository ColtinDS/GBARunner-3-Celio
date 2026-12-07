# ESP-IDF also runs this file in an early script pass where component paths
# are not set yet, so only check for the assets during the real configure.
if(NOT CMAKE_BUILD_EARLY_EXPANSION AND NOT EXISTS "${COMPONENT_DIR}/assets.bin")
    message(FATAL_ERROR "main/assets.bin is missing. Create it with: "
        "python build.py in the repository root, or python prepare_assets.py <sender .nds>")
endif()
idf_component_register(
    SRCS "main.c" "download_play.c"
    INCLUDE_DIRS "."
    PRIV_REQUIRES esp_wifi esp_event esp_netif esp_timer nvs_flash
    EMBED_FILES "assets.bin")
