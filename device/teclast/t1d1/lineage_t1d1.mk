DEVICE_PATH := $(call my-dir)

$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/aosp_base_telephony.mk)

$(call inherit-product, device/teclast/t1d1/device.mk)

PRODUCT_NAME := lineage_t1d1
PRODUCT_DEVICE := t1d1
PRODUCT_BRAND := Teclast
PRODUCT_MODEL := T40 Air
PRODUCT_MANUFACTURER := Teclast

PRODUCT_SYSTEM_NAME := T40Air_ROW_T1D1

PRODUCT_GMS_CLIENTID_BASE := android-teclast

PRODUCT_BUILD_PROP_OVERRIDES += \
    TARGET_DEVICE=t1d1 \
    PRODUCT_NAME=$(PRODUCT_SYSTEM_NAME) \
    PRIVATE_BUILD_DESC="lineage_t1d1-userdebug 14 lineage-21.0"
