DEVICE_PATH := $(call my-dir)

$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/aosp_base_telephony.mk)

$(call inherit-product, device/teclast/t1d1/device.mk)

PRODUCT_NAME := lineage_t1d1
PRODUCT_DEVICE := t1d1
PRODUCT_BRAND := Teclast
PRODUCT_MODEL := T40 Air
PRODUCT_MANUFACTURER := Teclast
