from fastapi import APIRouter, Depends, HTTPException

from app.core.security import any_profile
from app.integrations import dtn_client
from app.schemas.dtn import AdvanceRequest, PacketSend, ProfileSwitch, QueueSimulationRequest
from app.services import simulation_service

router = APIRouter(prefix="/dtn", tags=["DTN Communication (profils 1 et 2)"], dependencies=[Depends(any_profile)])


@router.get("/status", summary="État du lien avec la Terre et file d'attente en cours")
def status():
    return dtn_client.snapshot()


@router.get("/profiles", summary="Profils de liaison (LEO / Mars 22 min / blackout solaire)")
def profiles():
    return list(dtn_client.profiles().values())


@router.get("/history-stats", summary="Statistiques du journal historique de paquets")
def history_stats():
    return dtn_client.historical_stats()


@router.post("/send", summary="Met un message en file d'attente (priorité CRITICAL > ADVISORY > ROUTINE)")
def send(body: PacketSend):
    pkt = dtn_client.enqueue(body.crew_id, body.priority, body.payload_bytes, body.kind)
    return {"packet": pkt, "link": dtn_client.snapshot()}


@router.post("/advance", summary="Fait avancer l'horloge du lien de N secondes (démo)")
def advance(body: AdvanceRequest):
    return dtn_client.advance(body.seconds)


@router.post("/profile", summary="Change le profil de liaison (ex. entrée en blackout solaire)")
def switch(body: ProfileSwitch):
    return dtn_client.set_profile(body.profile_id)


@router.post("/reset", summary="Vide la file et remet l'horloge à 0")
def reset():
    return dtn_client.reset()


@router.post("/simulate", summary="Simulation de file d'attente à priorités (comparée à une file FIFO)")
def simulate(body: QueueSimulationRequest):
    try:
        return simulation_service.simulate_queue(
            body.duration_hours, body.profile_id, body.rate_multiplier, body.loss_rate, body.outages_h,
            body.custom_profile.model_dump() if body.custom_profile else None,
            [e.model_dump() for e in body.extra_packets], body.drain_hours, body.seed)
    except ValueError as e:
        raise HTTPException(422, str(e))
