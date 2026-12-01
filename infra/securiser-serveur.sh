#!/usr/bin/env bash
# Sécurise un serveur Ubuntu 24.04 neuf et installe Docker.
# À lancer une fois, en tant que « ubuntu » : ssh ubuntu@<ip> 'bash -s' < infra/securiser-serveur.sh
# Le pare-feu est celui de Lightsail (infra/lightsail.yaml) : pas d'ufw, que Docker contournerait.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "== Mises à jour du système"
sudo apt-get update -q
sudo apt-get -yq -o Dpkg::Options::=--force-confold upgrade
sudo apt-get -yq install fail2ban unattended-upgrades ca-certificates curl

echo "== SSH : clé seulement, pas de root"
# Ne touche pas TrustedUserCAKeys : la console SSH de Lightsail en a besoin.
sudo tee /etc/ssh/sshd_config.d/50-betterself.conf >/dev/null <<'EOF'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
MaxAuthTries 3
X11Forwarding no
EOF
sudo sshd -t
sudo systemctl reload ssh

echo "== fail2ban : bannit 1 h après 5 échecs SSH en 10 min"
sudo tee /etc/fail2ban/jail.d/betterself.local >/dev/null <<'EOF'
[sshd]
enabled = true
backend = systemd
maxretry = 5
findtime = 10m
bantime = 1h
EOF
sudo systemctl enable --now fail2ban
sudo systemctl restart fail2ban

echo "== Mises à jour de sécurité automatiques, redémarrage si nécessaire à 9 h UTC"
sudo tee /etc/apt/apt.conf.d/52betterself-upgrades >/dev/null <<'EOF'
Unattended-Upgrade::Remove-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "09:00";
EOF

echo "== Docker (dépôt officiel)"
if ! command -v docker >/dev/null; then
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -q
  sudo apt-get -yq install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
# Journaux Docker plafonnés : sans ça, ils finissent par remplir le disque.
sudo tee /etc/docker/daemon.json >/dev/null <<'EOF'
{
  "log-driver": "local",
  "log-opts": { "max-size": "10m", "max-file": "3" }
}
EOF
sudo systemctl enable --now docker
sudo systemctl restart docker
sudo usermod -aG docker ubuntu

echo "== Terminé"
[ -f /var/run/reboot-required ] && echo "Redémarrage requis par les mises à jour."
true
