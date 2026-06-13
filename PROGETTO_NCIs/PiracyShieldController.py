import threading
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import MAIN_DISPATCHER, CONFIG_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
import time

class PiracyShieldController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(PiracyShieldController, self).__init__(*args, **kwargs)
        self.datapaths = {}
        self.port_stats = {}
        self.lock = threading.Lock()  # Usa threading.Lock()
        self.THRESHOLD_RATIO = 0.8  # Soglia di throughput al 80% della capacità del link
        self.link_capacities = {
            1: 6,  # S1 <-> S3 (Mbps)
            2: 6,  # S2 <-> S3 (Mbps)
            3: 3,  # S3 <-> S4 (Mbps)
            4: 6,  # S4 <-> H3 (Mbps)
        }
        self.monitor_thread = threading.Thread(target=self._monitor)
        self.monitor_thread.start()

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, CONFIG_DISPATCHER])
    def _state_change_handler(self, ev):
        datapath = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            self.datapaths[datapath.id] = datapath
            self.install_default_flows(datapath)  # Installa i flussi di default all'avvio
        elif ev.state == CONFIG_DISPATCHER:
            self.datapaths.pop(datapath.id, None)

    def install_default_flows(self, datapath):
        """Installazione di flussi predefiniti per consentire la raggiungibilità tra gli host."""
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Flusso di default: inoltra tutto il traffico
        match = parser.OFPMatch()  # Match vuoto: corrisponde a tutti i pacchetti
        actions = [parser.OFPActionOutput(ofproto.OFPP_NORMAL)]  # Azione: inoltra normalmente
        instructions = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(
            datapath=datapath,
            priority=0,  # Priorità più bassa per i flussi predefiniti
            match=match,
            instructions=instructions
        )
        datapath.send_msg(mod)
        self.logger.info("Default flow installed on switch %s", datapath.id)

    def _monitor(self):
        while True:
            with self.lock:  # Usa il lock per sincronizzare l'accesso ai datapaths
                for dp in self.datapaths.values():
                    self._request_stats(dp)
            time.sleep(10)  # Intervallo di monitoraggio di 10 secondi

    def _request_stats(self, datapath):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        req = parser.OFPPortStatsRequest(datapath, 0, ofproto.OFPP_ANY)
        datapath.send_msg(req)

    @set_ev_cls(ofp_event.EventOFPPortStatsReply, MAIN_DISPATCHER)
    def _port_stats_reply_handler(self, ev):
        datapath = ev.msg.datapath
        with self.lock:
            for stat in ev.msg.body:
                port_no = stat.port_no
                tx_bytes = stat.tx_bytes
                duration_sec = stat.duration_sec
                link_capacity = self.link_capacities.get(port_no, 0)

                if link_capacity:
                    throughput = (tx_bytes * 8) / (duration_sec * 1024 * 1024)  # Convert to Mbps
                    threshold = self.THRESHOLD_RATIO * link_capacity

                    if throughput > threshold:
                        self.block_port(datapath, port_no)
                    else:
                        self.unblock_port(datapath, port_no)

    def block_port(self, datapath, port_no):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        match = parser.OFPMatch(in_port=port_no)
        instructions = []  # Nessuna azione significa che i pacchetti vengono bloccati
        mod = parser.OFPFlowMod(datapath=datapath, priority=100, match=match, instructions=instructions)
        datapath.send_msg(mod)
        self.logger.info("Blocked port %s on switch %s", port_no, datapath.id)

    def unblock_port(self, datapath, port_no):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        match = parser.OFPMatch(in_port=port_no)
        instructions = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, [])]  # Rimuove il blocco
        mod = parser.OFPFlowMod(datapath=datapath, priority=100, match=match, instructions=instructions, command=ofproto.OFPFC_DELETE)
        datapath.send_msg(mod)
        self.logger.info("Unblocked port %s on switch %s", port_no, datapath.id)

