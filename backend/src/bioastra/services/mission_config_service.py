from bioastra.repositories import mission_config_repository


def get_mission_configuration():
    countermeasures = mission_config_repository.get_all_countermeasures()
    link_profiles = mission_config_repository.get_all_dtn_link_profiles()

    return {
        "total_countermeasures": len(countermeasures),
        "total_link_profiles": len(link_profiles),
        "countermeasures": countermeasures,
        "link_profiles": link_profiles
    }


def get_countermeasure_details(action_id):
    countermeasure = mission_config_repository.get_countermeasure_by_id(action_id)

    if countermeasure is None:
        return None

    return {
        "countermeasure": countermeasure
    }


def get_dtn_link_profile_details(profile_id):
    profile = mission_config_repository.get_dtn_link_profile_by_id(profile_id)

    if profile is None:
        return None

    return {
        "link_profile": profile
    }