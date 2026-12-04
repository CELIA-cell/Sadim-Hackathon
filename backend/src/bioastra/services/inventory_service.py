from bioastra.repositories import inventory_repository


def get_inventory_overview():
    inventory = inventory_repository.get_all_inventory()

    total_resource_types = len(inventory)
    total_available_units = sum(
        item["available_quantity"] for item in inventory
    )

    return {
        "total_resource_types": total_resource_types,
        "total_available_units": total_available_units,
        "inventory": inventory
    }


def get_inventory_item_details(resource_id):
    item = inventory_repository.get_inventory_item(resource_id)

    if item is None:
        return None

    return {
        "item": item
    }