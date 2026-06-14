from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import MAIN_DISPATCHER, CONFIG_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib import hub

class TrafficMonitor(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]
    
    def __init__(self, *args, **kwargs):
        super(TrafficMonitor, self).__init__(*args, **kwargs)
        self.datapaths = {}
        self.monitor_thread = hub.spawn(self._monitor)
        self.THRESHOLD_FACTOR = 0.8  # Fattore di soglia del throughput (80% della capacità del link)
        
    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, CONFIG_DISPATCHER])
    def state_change_handler(self, ev):
        datapath = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            if datapath.id not in self.datapaths:
                self.logger.info(f'Switch {datapath.id} is connected')
                self.datapaths[datapath.id] = datapath
                self._install_default_flows(datapath)
        elif ev.state == 'DEAD_DISPATCHER':
            if datapath.id in self.datapaths:
                del self.datapaths[datapath.id]
                self.logger.info(f'Switch {datapath.id} is disconnected')

    def _install_default_flows(self, datapath):
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto
        match = parser.OFPMatch()  # Regola predefinita per inoltrare tutto
        actions = [parser.OFPActionOutput(ofproto.OFPP_NORMAL)]  # Inoltro di default
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(datapath=datapath, priority=0, match=match, instructions=inst)
        datapath.send_msg(mod)
        self.logger.info(f"Default flow installed on switch {datapath.id}")
    
    def _monitor(self):
        while True:
            for dp in self.datapaths.values():
                self._request_port_stats(dp)
            hub.sleep(10)
    
    def _request_port_stats(self, datapath):
        self.logger.info(f'Requesting port stats from switch {datapath.id}')
        parser = datapath.ofproto_parser
        req = parser.OFPPortStatsRequest(datapath, 0, datapath.ofproto.OFPP_ANY)
        datapath.send_msg(req)

    @set_ev_cls(ofp_event.EventOFPPortStatsReply, MAIN_DISPATCHER)
    def _port_stats_reply_handler(self, ev):
        datapath = ev.msg.datapath
        body = ev.msg.body

        for stat in sorted(body, key=lambda x: x.port_no):
            port_no = stat.port_no
            tx_bytes = stat.tx_bytes
            rx_bytes = stat.rx_bytes
            duration_sec = stat.duration_sec + (stat.duration_nsec / 1e9)

            throughput = (tx_bytes + rx_bytes) * 8 / duration_sec / 1e6  # Mbps
            self.logger.info(f'Switch {datapath.id} Port {port_no}: {throughput:.2f} Mbps')

            link_capacity = self._get_link_capacity(datapath.id, port_no)
            if throughput > link_capacity * self.THRESHOLD_FACTOR:
                self._block_port(datapath, port_no)
            else:
                self._unblock_port(datapath, port_no)

    def _get_link_capacity(self, switch_id, port_no):
        # Definisci le capacità dei link in base alla topologia
        link_capacities = {
            (1, 1): 6,  # h1-cpe1: 6 Mbps
            (2, 1): 6,  # h2-cpe2: 6 Mbps
            (1, 2): 3,  # cpe1-cpe3: 3 Mbps
            (2, 2): 3,  # cpe2-cpe3: 3 Mbps
            (3, 1): 3,  # cpe3-cpe4: 3 Mbps
            (4, 1): 6,  # cpe4-h3: 6 Mbps
        }
        return link_capacities.get((switch_id, port_no), 10)  # Default 10 Mbps if not defined

    def _block_port(self, datapath, port_no):
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto
        match = parser.OFPMatch(in_port=port_no)
        instructions = []  # Nessuna azione: blocco della porta
        mod = parser.OFPFlowMod(datapath=datapath, priority=10, match=match,
                                instructions=instructions)
        datapath.send_msg(mod)
        self.logger.info(f'Blocked port {port_no} on switch {datapath.id}')

    def _unblock_port(self, datapath, port_no):
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto
        match = parser.OFPMatch(in_port=port_no)
        instructions = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS,
                                                     [parser.OFPActionOutput(ofproto.OFPP_NORMAL)])]
        mod = parser.OFPFlowMod(datapath=datapath, command=ofproto.OFPFC_DELETE, match=match)
        datapath.send_msg(mod)
        self.logger.info(f'Unblocked port {port_no} on switch {datapath.id}')

