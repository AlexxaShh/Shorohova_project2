import argparse

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.util.element


IFC_FILEPATH = "model.ifc"
MODIFIED_OUTPUT = "modified.ifc"
FILTERED_DOORS_OUTPUT = "doors_filtered.ifc"


def main():
    # В этом варианте файл и ширину можно передать через консоль.
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=IFC_FILEPATH)
    parser.add_argument("--min-width", type=float, default=0.8)
    args = parser.parse_args()

    try:
        model = ifcopenshell.open(args.file)
    except Exception as error:
        print("Ошибка при открытии файла:", error)
        return

    print("===== Задание 1. Количество стен =====")
    walls = model.by_type("IfcWall")
    print("Количество стен:", len(walls))

    print("\n===== Задание 2. Первая стена =====")
    wall = None
    if len(walls) > 0:
        wall = walls[0]
        print("GlobalId:", getattr(wall, "GlobalId", None))
        print("Name:", getattr(wall, "Name", None))
        print("ObjectType:", getattr(wall, "ObjectType", None))
        print("IFC-тип:", wall.is_a())
    else:
        print("Стены не найдены.")

    print("\n===== Задание 3. Property Sets первой стены =====")
    if wall is None:
        print("Нет стены, свойства не выводятся.")
    else:
        psets = ifcopenshell.util.element.get_psets(wall)
        if len(psets) == 0:
            print("Property Sets нет.")
        for pset_name, props in psets.items():
            print("Pset:", pset_name)
            for prop_name, prop_value in props.items():
                print(" ", prop_name, prop_value)

    print("\n===== Задание 4. Этажи и схема модели =====")
    storeys = model.by_type("IfcBuildingStorey")
    print("IFC-схема:", model.schema)
    print("Количество этажей:", len(storeys))
    if len(storeys) == 0:
        print("Этажей нет.")
    for storey in storeys:
        print("Этаж:", getattr(storey, "Name", None), "Elevation:", getattr(storey, "Elevation", None))

    print("\n===== Задание 5. Двери =====")
    doors = model.by_type("IfcDoor")
    narrow = []
    if len(doors) == 0:
        print("Дверей нет.")
    for door in doors:
        width = getattr(door, "OverallWidth", None)
        height = getattr(door, "OverallHeight", None)
        print("Дверь:", getattr(door, "Name", None), "ширина:", width, "высота:", height)
        if width is not None and width < args.min_width:
            narrow.append(door)

    print("\n===== Задание 6. Узкие двери =====")
    if len(narrow) == 0:
        print("Узкие двери не найдены.")
    for door in narrow:
        print("Узкая дверь:", getattr(door, "Name", None), "ширина:", getattr(door, "OverallWidth", None))
    print("Всего узких дверей:", len(narrow))

    print("\n===== Задание 7. Изменение стены и сохранение файлов =====")
    if wall is None:
        print("Стену изменить не получилось, потому что ее нет.")
    else:
        old_name = getattr(wall, "Name", None)
        if old_name is None:
            old_name = "Без имени"
        wall.Name = "MODIFIED_" + old_name

        # Для свойства IsExternal нужен Pset_WallCommon.
        pset = None
        for rel in getattr(wall, "IsDefinedBy", []) or []:
            definition = getattr(rel, "RelatingPropertyDefinition", None)
            if definition is not None and definition.is_a("IfcPropertySet"):
                if getattr(definition, "Name", None) == "Pset_WallCommon":
                    pset = definition
        if pset is None:
            pset = ifcopenshell.api.run("pset.add_pset", model, product=wall, name="Pset_WallCommon")
        ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties={"IsExternal": True})
        print("Первая стена изменена.")

    model.write(MODIFIED_OUTPUT)
    print("Измененная модель сохранена:", MODIFIED_OUTPUT)

    try:
        only_doors_file = ifcopenshell.file(schema=model.schema)
        for type_name in ["IfcProject", "IfcSite", "IfcBuilding", "IfcBuildingStorey"]:
            for obj in model.by_type(type_name):
                only_doors_file.add(obj)
        for door in narrow:
            only_doors_file.add(door)
        only_doors_file.write(FILTERED_DOORS_OUTPUT)
    except Exception as error:
        # Это запасной вариант, потому что IFC-объекты могут зависеть друг от друга.
        print("Не удалось сохранить только отфильтрованные двери:", error)
        print("Сохраняю копию модели.")
        model.write(FILTERED_DOORS_OUTPUT)

    check = ifcopenshell.open(FILTERED_DOORS_OUTPUT)
    print("Файл с дверями сохранен:", FILTERED_DOORS_OUTPUT)
    print("Количество дверей после открытия:", len(check.by_type("IfcDoor")))


if __name__ == "__main__":
    main()
