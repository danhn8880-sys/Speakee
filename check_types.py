"""Script to check scenario types and scenarios in database"""

from module.database.postgre.database import db
from module.database.postgre.tables import ScenarioType, Scenario

with db():
    # Check ScenarioTypes
    types = db.session.query(ScenarioType).all()
    print(f"📋 Scenario Types ({len(types)}):")
    if types:
        for t in types:
            print(f"  ✓ ID: {t.id}, Name: {t.type_name}")
    else:
        print("  ⚠️  No scenario types found!")

    # Check Scenarios
    scenarios = (
        db.session.query(Scenario.id, Scenario.title, Scenario.type_id).limit(15).all()
    )
    print(f"\n📚 Scenarios (first 15 of total):")
    if scenarios:
        for s in scenarios:
            type_name = "None" if s.type_id is None else f"Type {s.type_id}"
            print(f"  • ID: {s.id}, Type: {type_name}, Title: {s.title[:40]}")
    else:
        print("  ⚠️  No scenarios found!")

    # Count scenarios by type
    print(f"\n📊 Scenarios per Type:")
    for t in types:
        count = db.session.query(Scenario).filter(Scenario.type_id == t.id).count()
        print(f"  {t.type_name}: {count} scenarios")

    null_count = db.session.query(Scenario).filter(Scenario.type_id.is_(None)).count()
    if null_count > 0:
        print(f"  ⚠️  NULL type_id: {null_count} scenarios")
