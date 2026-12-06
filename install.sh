#!/usr/bin/env bash
set -euo pipefail

APP_NAME="KuvixRemote-Host"
DESKTOP_ENTRY_NAME="KuvixRemote-Host.desktop"
SOURCE_DIR="dist/${APP_NAME}"
INSTALL_DIR="/opt/${APP_NAME}"
ICON_TARGET="${INSTALL_DIR}/icon.png"
BIN_LINK="/usr/local/bin/kuvixremote-host"
DESKTOP_DIR="${HOME}/.local/share/applications"

if [ ! -d "${SOURCE_DIR}" ] || [ ! -x "${SOURCE_DIR}/${APP_NAME}" ]; then
    echo "Hata: '${SOURCE_DIR}/${APP_NAME}' bulunamadı veya çalıştırılabilir değil."
    echo "Önce derleme yapmalısın: pyinstaller --clean --noconfirm main.spec"
    exit 1
fi

echo "[1/4] Uygulama dizini '${INSTALL_DIR}' konumuna kuruluyor..."
sudo mkdir -p "${INSTALL_DIR}"
sudo rm -rf "${INSTALL_DIR:?}/"*
sudo cp -a "${SOURCE_DIR}/." "${INSTALL_DIR}/"
sudo chmod +x "${INSTALL_DIR}/${APP_NAME}"

echo "[2/4] İkon dosyası kopyalanıyor..."
if [ -f "assets/icon.png" ]; then
    sudo cp "assets/icon.png" "${ICON_TARGET}"
    ICON_FIELD="Icon=${ICON_TARGET}"
else
    echo "Uyarı: 'assets/icon.png' bulunamadı, varsayılan ikon kullanılacak."
    ICON_FIELD="Icon=application-x-executable"
fi

echo "[3/4] Komut bağlantısı oluşturuluyor (${BIN_LINK})..."
sudo ln -sf "${INSTALL_DIR}/${APP_NAME}" "${BIN_LINK}"

echo "[4/4] .desktop kısayolu oluşturuluyor (${DESKTOP_DIR}/${DESKTOP_ENTRY_NAME})..."
mkdir -p "${DESKTOP_DIR}"
cat <<EOF > "${DESKTOP_DIR}/${DESKTOP_ENTRY_NAME}"
[Desktop Entry]
Type=Application
Name=KuvixRemote Host
Comment=Remote mouse and keyboard host over UDP
Exec=${INSTALL_DIR}/${APP_NAME}
${ICON_FIELD}
Terminal=false
Categories=Utility;Network;
EOF
chmod +x "${DESKTOP_DIR}/${DESKTOP_ENTRY_NAME}"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${DESKTOP_DIR}" >/dev/null 2>&1 || true
fi

echo "Kurulum tamamlandı! Uygulama menüsünden 'KuvixRemote Host' olarak açabilirsin."