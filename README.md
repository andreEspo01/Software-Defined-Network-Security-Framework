# Progetto NCIs – Network and Cloud Infrastructures

**Autore:** Andrea Esposito  
**Corso:** Network and Cloud Infrastructures (NCIs) – Laurea Magistrale  
**GitHub:** [andreEspo01](https://github.com/andreEspo01)

---

## Descrizione

Questo repository contiene il progetto realizzato per l'esame di **Network and Cloud Infrastructures (NCIs)**. Il lavoro esplora la simulazione di reti SDN (Software-Defined Networking) tramite **Mininet** e la gestione del traffico tramite controller **Ryu** basati su **OpenFlow 1.3**.

Il progetto include:
- Topologie di rete virtualizzate con link vincolati (bandwidth e delay)
- Controller SDN per il forwarding L2 e il monitoraggio del traffico
- Simulazione di attacchi DoS via UDP flooding
- Un controller ispirato al sistema **Piracy Shield** per il blocco dinamico delle porte in caso di sovraccarico
- Script per la raccolta e visualizzazione delle metriche di rete (throughput, jitter, latenza)

---

## Struttura del repository

```
.
├── topology.py               # Topologia base: 3 host, 4 switch OVS
├── topology2.py              # Topologia estesa: 4 host, 4 switch OVS
├── controller.py             # Controller Ryu – L2 learning switch (OpenFlow 1.3)
├── monitor_controller.py     # Controller Ryu – monitoraggio throughput e blocco porte
├── PiracyShieldController.py # Controller Ryu – blocco dinamico ispirato a Piracy Shield
├── networks_metrics.py       # Script Python per la visualizzazione delle metriche di rete
├── run_dos_sim.sh            # Script shell per simulare un attacco DoS con iperf
├── COMANDI_iperf.txt         # Comandi iperf utili per i test
├── PROGETTO_NCIs_ESPOSITO_ANDREA.pptx  # Slide di presentazione del progetto
└── project_work.pdf          # Relazione/documentazione del progetto
```

---

## Topologie di rete

### `topology.py` – Topologia base
- **3 host:** h1 (`10.0.0.1`), h2 (`10.0.0.2`), h3 (`10.0.0.3`)
- **4 switch OVS:** s1, s2, s3, s4
- **Link:**
  - h1 ↔ s1: 6 Mbps, 0.0025 ms
  - h2 ↔ s2: 6 Mbps, 0.0025 ms
  - s1 ↔ s3: 3 Mbps, 25 ms
  - s2 ↔ s3: 3 Mbps, 25 ms
  - s3 ↔ s4: 3 Mbps, 25 ms
  - s4 ↔ h3: 6 Mbps, 0.0025 ms
- Controller remoto su `127.0.0.1:6653`

### `topology2.py` – Topologia estesa
- Aggiunge **h4** (`10.0.0.4`) collegato a s1 (stesso segmento di h1)
- Stessa struttura di link del resto della rete

---

## Controller SDN

### `controller.py` – L2 Learning Switch
Controller Ryu base che implementa un **L2 learning switch** con OpenFlow 1.3. Apprende dinamicamente le associazioni MAC→porta e installa flow entry per evitare flooding ripetuto.

### `monitor_controller.py` – Traffic Monitor
Controller Ryu per il **monitoraggio continuo del throughput** sulle porte degli switch (polling ogni 10 secondi tramite `OFPPortStatsRequest`). Se il throughput supera l'**80% della capacità del link**, la porta viene bloccata con una flow entry a priorità alta; viene sbloccata appena il traffico rientra nella soglia.

Capacità dei link configurate:
| Switch | Porta | Capacità |
|--------|-------|----------|
| s1     | 1     | 6 Mbps   |
| s2     | 1     | 6 Mbps   |
| s1     | 2     | 3 Mbps   |
| s2     | 2     | 3 Mbps   |
| s3     | 1     | 3 Mbps   |
| s4     | 1     | 6 Mbps   |

### `PiracyShieldController.py` – Piracy Shield Controller
Controller ispirato al meccanismo **Piracy Shield** (sistema italiano di blocco contenuti illeciti). Monitora il traffico in uscita per porta e blocca dinamicamente le porte che superano la soglia dell'80% della capacità configurata. Usa `threading.Lock` per la gestione concorrente dei datapaths e installa flussi di default al momento della connessione di ogni switch.

---

## Simulazione attacco DoS

### `run_dos_sim.sh`
Script che avvia tre flussi di traffico contemporaneamente nell'ambiente Mininet:
1. **Server UDP** su h3 (iperf in modalità server)
2. **UDP flooding** da h1 → h3 a 100 Mbps (simulazione DoS)
3. **Traffico TCP legittimo** da h2 → h3 (10 secondi)

```bash
chmod +x run_dos_sim.sh
sudo ./run_dos_sim.sh
```

---

## Metriche di rete

### `networks_metrics.py`
Script Python che legge i dati di throughput, jitter e latenza da file di testo (`throughput.txt`, `latency.txt`) generati da iperf, e produce tre grafici sovrapposti tramite `matplotlib`:
- Throughput (Mbps) nel tempo
- Jitter (ms) nel tempo
- Latenza (ms) nel tempo

**Dipendenze:**
```bash
pip install matplotlib
```

**Esecuzione:**
```bash
python networks_metrics.py
```

I file di input devono contenere righe con almeno tre valori numerici (tempo, throughput, jitter) per `throughput.txt` e due valori (tempo, latenza) per `latency.txt`.

---

## Prerequisiti

| Strumento | Versione consigliata |
|-----------|----------------------|
| [Mininet](http://mininet.org/) | 2.3+ |
| [Ryu SDN Framework](https://ryu-sdn.org/) | 4.x |
| Python | 3.x |
| Open vSwitch (OVS) | 2.x |
| iperf | 2.x |
| matplotlib | 3.x |

---

## Avvio rapido

### 1. Avviare il controller Ryu
```bash
# Controller base L2
ryu-manager controller.py

# Oppure controller con monitoraggio
ryu-manager monitor_controller.py

# Oppure Piracy Shield Controller
ryu-manager PiracyShieldController.py
```

### 2. Avviare la topologia Mininet (in un altro terminale)
```bash
sudo python topology.py
# oppure
sudo python topology2.py
```

### 3. Testare la connettività
```bash
# Nella CLI di Mininet
mininet> pingall
```

### 4. Generare traffico con iperf
```bash
# Consultare COMANDI_iperf.txt per i comandi dettagliati
# Oppure lanciare la simulazione DoS
sudo ./run_dos_sim.sh
```

---

## Documentazione

- `project_work.pdf` – Relazione completa del progetto
- `PROGETTO_NCIs_ESPOSITO_ANDREA.pptx` – Slide di presentazione
- `COMANDI_iperf.txt` – Riferimento rapido ai comandi iperf utilizzati nei test

---

## Licenza

Il codice base di `controller.py` è derivato dall'esempio ufficiale Ryu, distribuito sotto licenza **Apache License 2.0**.  
Il resto del materiale è prodotto accademico di **Andrea Esposito**.
