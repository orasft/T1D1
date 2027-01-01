VENDOR_PATH := $(call my-dir)

PRODUCT_COPY_FILES += \
    $(VENDOR_PATH)/fstab.t1d1:$(TARGET_COPY_OUT_VENDOR)/etc/fstab.t1d1

$(call inherit-product-if-exists, $(VENDOR_PATH)/device-vendor.mk)
