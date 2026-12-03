from models import SessionLocal, Material, Site, Operation


def fill_test_data():
    db = SessionLocal()
    if db.query(Material).count() > 0:
        db.close()
        return

    m1 = Material(name="Цемент М500 (мешок 50 кг)", unit="меш.", price=520.0, min_qty=30, qty=85)
    m2 = Material(name="Арматура А500С 12 мм", unit="т", price=58000.0, min_qty=2.0, qty=4.5)
    m3 = Material(name="Кирпич рядовой полнотелый", unit="шт.", price=24.5, min_qty=1000, qty=650)
    m4 = Material(name="Песок строительный мытый", unit="м3", price=1450.0, min_qty=10.0, qty=25.0)
    m5 = Material(name="Утеплитель Технониколь 100 мм", unit="уп.", price=1890.0, min_qty=15, qty=12)
    m6 = Material(name="Смесь штукатурная Волма Слой", unit="меш.", price=490.0, min_qty=20, qty=42)

    s1 = Site(name="ЖК «Горный», корпус 2", address="ул. Кцоева, 45", foreman="Дзагоев А.Р.")
    s2 = Site(name="Складской комплекс «Юг»", address="пр. Коста, 112", foreman="Тедеев М.В.")
    s3 = Site(name="Коттеджный посёлок «Алханчурт»", address="участок №14", foreman="Бигаев С.К.")

    db.add_all([m1, m2, m3, m4, m5, m6, s1, s2, s3])
    db.commit()

    op1 = Operation(op_type="Приход", material_id=m1.id, amount=100, supplier="ООО «СтройБаза»", note="Накладная №142")
    op2 = Operation(op_type="Расход", material_id=m1.id, site_id=s1.id, amount=15, note="На кладку 3 этажа")
    op3 = Operation(op_type="Расход", material_id=m3.id, site_id=s2.id, amount=350, note="Перегородки")
    op4 = Operation(op_type="Приход", material_id=m2.id, amount=4.5, supplier="ТД «МеталлСервис»", note="Партия №8")

    db.add_all([op1, op2, op3, op4])
    db.commit()
    db.close()