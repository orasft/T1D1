DEVICE_PATH := $(call my-dir)

TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_ABI2 := armeabi-v7a
TARGET_CPU_ABI_LIST := arm64-v8a,armeabi-v7a,armeabi
TARGET_CPU_ABI_LIST_64_BIT := arm64-v8a
TARGET_CPU_ABI_LIST_32_BIT := armeabi-v7a,armeabi

TARGET_BOARD_PLATFORM := ums512
TARGET_BOARD_PLATFORM_GPU := mali-g52
TARGET_BOARD_SUFFIX := _64

TARGET_NO_BOOTLOADER := true
TARGET_BOOTLOADER_BOARD_NAME := t1d1

TARGET_KERNEL_SOURCE := kernel/teclast/t1d1
TARGET_KERNEL_CONFIG := t1d1_defconfig
BOARD_KERNEL_IMAGE_NAME := Image
BOARD_KERNEL_BASE := 0x40000000
BOARD_KERNEL_PAGESIZE := 4096
BOARD_KERNEL_CMDLINE := androidboot.hardware=ums512 console=ttyS1,921600n8
BOARD_MKBOOTIMG_ARGS += --kernel_offset 0x00008000 --ramdisk_offset 0x05400000 --tags_offset 0x00000100 --pagesize $(BOARD_KERNEL_PAGESIZE)

BOARD_BOOT_HEADER_VERSION := 4
TARGET_USES_MKE2FS := true

AB_OTA_UPDATER := true
AB_OTA_PARTITIONS := \
    boot \
    dtbo \
    odm \
    product \
    system \
    system_ext \
    vbmeta \
    vbmeta_system \
    vbmeta_vendor \
    vendor \
    vendor_boot

PRODUCT_USES_DYNAMIC_PARTITIONS := true
PRODUCT_USES_VIRTUAL_A_B := true

TARGET_RELEASETOOLS_EXTENSIONS := device/teclast/t1d1

BOARD_AVB_ENABLE := true
BOARD_AVB_VBMETA_SYSTEM := system system_ext product
BOARD_AVB_VBMETA_SYSTEM_KEY_PATH := external/avb/test/data/testkey_rsa2048.pem
BOARD_AVB_VBMETA_CUSTOM := vbmeta_vendor vbmeta_odm
BOARD_AVB_VBMETA_VENDOR := vendor
BOARD_AVB_VBMETA_ODM := odm

TARGET_SCREEN_DENSITY := 240

TARGET_FACE_UNLOCK_SUPPORTED := false
TARGET_USES_FOD := false
