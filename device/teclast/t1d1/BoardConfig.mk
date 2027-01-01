# Черновик для T1D1 V1.04. Не используется при сборке vendor_boot.
DEVICE_PATH := $(call my-dir)

TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_BOARD_PLATFORM := ums9230

TARGET_NO_BOOTLOADER := true
TARGET_KERNEL_SOURCE := kernel/teclast/t1d1
TARGET_KERNEL_CONFIG := t1d1_defconfig
BOARD_KERNEL_IMAGE_NAME := Image
BOARD_BOOT_HEADER_VERSION := 4
TARGET_USES_MKE2FS := true

# Ключи и цепочки подписи требуют отдельной проверки. OTA не включать.
BOARD_AVB_ENABLE := true
include vendor/teclast/t1d1/BoardConfigVendor.mk
