from bioastra.repositories import crew_repository


def get_crew_overview():

    crew = crew_repository.get_all_crew()

    return {
        "total_crew": len(crew),
        "crew_members": crew
    }


def get_crew_details(crew_id):

    crew = crew_repository.get_crew_by_id(crew_id)

    if crew is None:
        return None

    biometrics = crew_repository.get_latest_biometrics(
        crew_id
    )

    return {
        "crew": crew,
        "latest_biometrics": biometrics
    }


def get_crew_history(crew_id, limit=100):

    crew = crew_repository.get_crew_by_id(crew_id)

    if crew is None:
        return None

    history = crew_repository.get_biometrics_history(
        crew_id,
        limit
    )

    return {
        "crew_id": crew_id,
        "total_records": len(history),
        "history": history
    }