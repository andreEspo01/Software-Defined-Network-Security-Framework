import matplotlib.pyplot as plt
import re

# Funzione per leggere i dati di throughput e jitter da un file
def read_throughput_jitter(filename):
    throughput = []
    jitter = []
    try:
        with open(filename, 'r') as file:
            for line in file:
                # Usa una regex per estrarre solo i numeri dalla riga
                numbers = re.findall(r"[-+]?\d*\.\d+|\d+", line)
                if len(numbers) >= 3:  # Assumi che le colonne siano tempo, throughput e jitter
                    t = float(numbers[1])  # Throughput in Mbps (secondo valore)
                    j = float(numbers[2])  # Jitter in ms (terzo valore)
                    throughput.append(t)
                    jitter.append(j)
                else:
                    print(f"Riga non valida o incompleta: {line}")
    except FileNotFoundError:
        print(f"Errore: Il file {filename} non esiste.")
    return throughput, jitter

# Funzione per leggere i dati di latenza da un file
def read_latency(filename):
    latency = []
    try:
        with open(filename, 'r') as file:
            for line in file:
                # Usa una regex per estrarre solo i numeri dalla riga
                numbers = re.findall(r"[-+]?\d*\.\d+|\d+", line)
                if len(numbers) >= 2:  # Assumi che le colonne siano tempo e latenza
                    l = float(numbers[1])  # Latenza in ms (secondo valore)
                    latency.append(l)
                else:
                    print(f"Riga non valida o incompleta: {line}")
    except FileNotFoundError:
        print(f"Errore: Il file {filename} non esiste.")
    return latency

# Funzione per generare i grafici di throughput, jitter e latenza
def plot_metrics(throughput, jitter, latency):
    if not throughput or not jitter or not latency:
        print("Dati mancanti: throughput, jitter o latenza non validi.")
        return

    # Imposta una figura più alta per poter visualizzare i grafici uno sotto l'altro
    plt.figure(figsize=(12, 18))

    # Throughput plot
    plt.subplot(3, 1, 1)  # 3 righe, 1 colonna, primo grafico
    plt.plot(throughput, label='Throughput (Mbps)', color='b')
    plt.xlabel('Tempo (s)')
    plt.ylabel('Throughput (Mbps)')
    plt.title('Throughput Over Time')
    plt.legend()

    # Jitter plot
    plt.subplot(3, 1, 2)  # 3 righe, 1 colonna, secondo grafico
    plt.plot(jitter, label='Jitter (ms)', color='r')
    plt.xlabel('Tempo (s)')
    plt.ylabel('Jitter (ms)')
    plt.title('Jitter Over Time')
    plt.legend()

    # Latency plot
    plt.subplot(3, 1, 3)  # 3 righe, 1 colonna, terzo grafico
    plt.plot(latency, label='Latenza (ms)', color='g')
    plt.xlabel('Tempo (s)')
    plt.ylabel('Latenza (ms)')
    plt.title('Latency Over Time')
    plt.legend()

    plt.tight_layout()  # Migliora la disposizione dei grafici
    plt.show()

# Lettura dei dati dai file
throughput, jitter = read_throughput_jitter('throughput.txt')
latency = read_latency('latency.txt')

# Verifica dei dati letti
print(f"Throughput data: {throughput}")
print(f"Jitter data: {jitter}")
print(f"Latency data: {latency}")

# Genera i grafici solo se i dati sono validi
plot_metrics(throughput, jitter, latency)

