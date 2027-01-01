VENDOR_PATH := $(call my-dir)

# fstab.t1d1 — эталон для сверки с GSI. Не устанавливать в /vendor.
$(call inherit-product-if-exists, $(VENDOR_PATH)/device-vendor.mk)
