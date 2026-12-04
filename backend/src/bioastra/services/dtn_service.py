
from bioastra.repositories import dtn_repository


def get_historical_packet_overview(limit=100):

    packets = dtn_repository.get_all_historical_packets(limit)

    return {
        "total_packets": dtn_repository.get_historical_packet_count(),
        "returned_packets": len(packets),
        "packets": packets
    }


def get_historical_packet_details(packet_id):

    packet = dtn_repository.get_historical_packet_by_id(
        packet_id
    )

    if packet is None:
        return None

    return {
        "packet": packet
    }
def get_history_stats():
    rows = dtn_repository.get_history_stats()

    return {
        "total_packets": dtn_repository.get_historical_packet_count(),
        "by_priority_and_status": rows,
    }