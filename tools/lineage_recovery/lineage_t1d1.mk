# В отдельном дереве lineage-21.0 использовать только цель vendorbootimage.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/compression.mk)

PRODUCT_NAME := lineage_t1d1
PRODUCT_DEVICE := t1d1
PRODUCT_BRAND := Teclast
PRODUCT_MODEL := T40 Air
PRODUCT_MANUFACTURER := Teclast
PRODUCT_SHIPPING_API_LEVEL := 33
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_BUILD_SUPER_PARTITION := false
PRODUCT_BUILD_SUPER_EMPTY_IMAGE := false
PRODUCT_DEFAULT_DEV_CERTIFICATE := vendor/teclast/security/t1d1-release
PRODUCT_VENDOR_PROPERTIES += ro.build.ab_update=true
PRODUCT_PACKAGES += \
    fastbootd \
    update_engine_sideload \
    t1d1_boot_hal \
    android.hardware.health@2.1-impl.recovery

PRODUCT_COPY_FILES += \
    device/teclast/t1d1/fstab.ums9230_1h10:$(TARGET_COPY_OUT_VENDOR_RAMDISK)/first_stage_ramdisk/fstab.ums9230_1h10 \
    device/teclast/t1d1/init.recovery.ums9230_1h10.rc:recovery/root/init.recovery.ums9230_1h10.rc \
    device/teclast/t1d1/ueventd.ums9230_1h10.rc:recovery/root/ueventd.ums9230_1h10.rc
