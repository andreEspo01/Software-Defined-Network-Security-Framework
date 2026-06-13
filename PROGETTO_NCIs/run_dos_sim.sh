#!/bin/bash

# Avvia il server iperf UDP su h3
echo "Starting UDP server on h3"
sudo mnexec -a $(pgrep -f "mininet:h3") iperf -s -u -i 1 &

# Avvia il client UDP su h1 verso h3 (simulazione DoS)
echo "Starting UDP traffic (DoS) from h1 to h3"
sudo mnexec -a $(pgrep -f "mininet:h1") iperf -c 10.0.0.3 -u -b 100M &

# Avvia il client TCP su h2 verso h3
echo "Starting TCP traffic from h2 to h3"
sudo mnexec -a $(pgrep -f "mininet:h2") iperf -c 10.0.0.3 -t 10 &

