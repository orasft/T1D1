#pragma once

#include <map>
#include <string>

namespace t1d1 {
// Первичная установка принимает только полный пакет одного устройства.
// Это дополнение к проверкам подписи, версии и совместимости в Lineage.
inline bool FullPackage(const std::map<std::string, std::string>& metadata) {
  const auto device = metadata.find("pre-device");
  const auto type = metadata.find("ota-type");
  return device != metadata.end() && device->second == "t1d1" &&
         type != metadata.end() && type->second == "AB" &&
         !metadata.count("pre-build") && !metadata.count("pre-build-incremental") &&
         !metadata.count("ota-downgrade") && !metadata.count("spl-downgrade") &&
         !metadata.count("ota-wipe");
}
}  // namespace t1d1
