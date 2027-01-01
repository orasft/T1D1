DEVICE_PATH := $(call my-dir)

PRODUCT_SOONG_NAMESPACES += $(DEVICE_PATH)
PRODUCT_USES_DYNAMIC_PARTITIONS := true
PRODUCT_USES_VIRTUAL_A_B := true
PRODUCT_ENFORCE_RRO_TARGETS := *

$(call inherit-product, vendor/teclast/t1d1/vendor.mk)
