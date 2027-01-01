DEVICE_PATH := $(call my-dir)

PRODUCT_SOONG_NAMESPACES += \
    $(DEVICE_PATH)

PRODUCT_PACKAGES += \
    android.hardware.boot@1.2-service \
    libandroidicu \
    vndservicemanager

PRODUCT_ENFORCE_RRO_TARGETS := *

$(call inherit-product, vendor/teclast/t1d1/vendor.mk)
