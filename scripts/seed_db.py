import os
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import bcrypt
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.db.models import Base, Order, OrderItem, Product, Shipment, SupportTicket, User

load_dotenv()

DATABASE_URL = os.getenv(
    "SYNC_DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/lets_try",
)


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def build_products() -> list[dict]:
    return [
        {
            "sku_id": "SKU-MKH-001",
            "name": "Roasted Peri-Peri Makhana",
            "category": "makhana",
            "price_inr": Decimal("199.00"),
            "ingredients": "Fox Nuts, Olive Oil, Peri-Peri Spice Mix, Rock Salt",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 120, "protein_g": 3.5, "fat_g": 4.0, "carbs_g": 18.0, "fiber_g": 2.1},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-MKH-002",
            "name": "Cream & Onion Makhana",
            "category": "makhana",
            "price_inr": Decimal("199.00"),
            "ingredients": "Fox Nuts, Rice Bran Oil, Milk Solids, Onion Powder, Parsley",
            "allergens": "Contains: Milk",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 130, "protein_g": 3.8, "fat_g": 5.0, "carbs_g": 17.5, "fiber_g": 1.9},
            "is_vegan": False,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-MKH-003",
            "name": "Classic Salted Makhana",
            "category": "makhana",
            "price_inr": Decimal("179.00"),
            "ingredients": "Fox Nuts, Cold-Pressed Sunflower Oil, Himalayan Pink Salt",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 110, "protein_g": 3.4, "fat_g": 3.2, "carbs_g": 17.0, "fiber_g": 2.0},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-MKH-004",
            "name": "Herb & Garlic Makhana",
            "category": "makhana",
            "price_inr": Decimal("199.00"),
            "ingredients": "Fox Nuts, Olive Oil, Roasted Garlic, Oregano, Thyme, Black Pepper",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 118, "protein_g": 3.5, "fat_g": 3.8, "carbs_g": 17.5, "fiber_g": 2.2},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-MKH-005",
            "name": "Pudina Makhana",
            "category": "makhana",
            "price_inr": Decimal("189.00"),
            "ingredients": "Fox Nuts, Sunflower Oil, Dried Mint Leaves, Cumin, Black Salt",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 115, "protein_g": 3.4, "fat_g": 3.5, "carbs_g": 17.2, "fiber_g": 2.1},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-CHP-001",
            "name": "Baked Millet Chips — Tomato Blast",
            "category": "chips",
            "price_inr": Decimal("149.00"),
            "ingredients": "Jowar Flour, Bajra Flour, Tomato Powder, Rice Bran Oil, Spices",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 135, "protein_g": 3.0, "fat_g": 4.2, "carbs_g": 21.0, "fiber_g": 2.8},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-CHP-002",
            "name": "Baked Millet Chips — Pudina",
            "category": "chips",
            "price_inr": Decimal("149.00"),
            "ingredients": "Jowar Flour, Ragi Flour, Mint Powder, Sunflower Oil, Rock Salt",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 132, "protein_g": 3.1, "fat_g": 4.0, "carbs_g": 20.5, "fiber_g": 2.9},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-CHP-003",
            "name": "Quinoa Puffs — Masala",
            "category": "chips",
            "price_inr": Decimal("169.00"),
            "ingredients": "Quinoa Flour, Corn Meal, Rice Flour, Indian Masala Blend, Olive Oil",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 128, "protein_g": 4.2, "fat_g": 3.5, "carbs_g": 19.8, "fiber_g": 2.4},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-CHP-004",
            "name": "Ragi Chips — Black Pepper",
            "category": "chips",
            "price_inr": Decimal("159.00"),
            "ingredients": "Finger Millet Flour, Tapioca Starch, Cracked Black Pepper, Sunflower Oil",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 130, "protein_g": 2.9, "fat_g": 3.9, "carbs_g": 21.2, "fiber_g": 3.1},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-CHP-005",
            "name": "Jowar Puffs — Cheese",
            "category": "chips",
            "price_inr": Decimal("159.00"),
            "ingredients": "Sorghum Flour, Cheese Powder, Milk Solids, Rice Bran Oil, Salt",
            "allergens": "Contains: Milk",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 140, "protein_g": 4.0, "fat_g": 5.2, "carbs_g": 19.0, "fiber_g": 2.0},
            "is_vegan": False,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-BAR-001",
            "name": "Oats & Honey Granola Bar",
            "category": "bars",
            "price_inr": Decimal("89.00"),
            "ingredients": "Rolled Oats, Wildflower Honey, Almonds, Raisins, Cinnamon",
            "allergens": "Contains: Gluten, Tree Nuts",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 165, "protein_g": 4.5, "fat_g": 5.5, "carbs_g": 24.0, "fiber_g": 3.2},
            "is_vegan": False,
            "is_gluten_free": False,
        },
        {
            "sku_id": "SKU-BAR-002",
            "name": "Dark Chocolate Protein Bar",
            "category": "bars",
            "price_inr": Decimal("129.00"),
            "ingredients": "Whey Protein Isolate, Dark Chocolate, Cocoa Butter, Soy Lecithin, Chicory Fiber",
            "allergens": "Contains: Milk, Soy",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 210, "protein_g": 20.0, "fat_g": 7.0, "carbs_g": 16.0, "fiber_g": 5.0},
            "is_vegan": False,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-BAR-003",
            "name": "Peanut Butter Energy Bar",
            "category": "bars",
            "price_inr": Decimal("99.00"),
            "ingredients": "Roasted Peanuts, Dates, Pea Protein, Chia Seeds, Sea Salt",
            "allergens": "Contains: Peanuts",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 195, "protein_g": 12.0, "fat_g": 9.0, "carbs_g": 18.0, "fiber_g": 4.0},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-BAR-004",
            "name": "Almond Crunch Protein Bar",
            "category": "bars",
            "price_inr": Decimal("139.00"),
            "ingredients": "Roasted Almonds, Whey Concentrate, Dates, Honey, Cardamom",
            "allergens": "Contains: Tree Nuts, Milk",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 215, "protein_g": 18.0, "fat_g": 9.5, "carbs_g": 15.0, "fiber_g": 3.8},
            "is_vegan": False,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-TRL-001",
            "name": "Mixed Nuts Trail Mix",
            "category": "trail_mix",
            "price_inr": Decimal("349.00"),
            "ingredients": "Almonds, Cashews, Peanuts, Walnuts, Pumpkin Seeds, Black Raisins",
            "allergens": "Contains: Tree Nuts, Peanuts",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 180, "protein_g": 6.0, "fat_g": 14.0, "carbs_g": 9.0, "fiber_g": 2.5},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-TRL-002",
            "name": "Seeds & Berries Trail Mix",
            "category": "trail_mix",
            "price_inr": Decimal("299.00"),
            "ingredients": "Pumpkin Seeds, Sunflower Seeds, Dried Cranberries, Blueberries, Almonds",
            "allergens": "Contains: Tree Nuts",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 160, "protein_g": 5.2, "fat_g": 10.5, "carbs_g": 12.0, "fiber_g": 3.0},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-TRL-003",
            "name": "Cranberry Almond Mix",
            "category": "trail_mix",
            "price_inr": Decimal("329.00"),
            "ingredients": "California Almonds, Dried Cranberries, Cashews, Rock Salt",
            "allergens": "Contains: Tree Nuts",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 170, "protein_g": 5.5, "fat_g": 12.0, "carbs_g": 11.0, "fiber_g": 2.8},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-TRL-004",
            "name": "Wasabi Almonds",
            "category": "trail_mix",
            "price_inr": Decimal("379.00"),
            "ingredients": "Roasted California Almonds, Wasabi Powder, Sea Salt, Rice Bran Oil",
            "allergens": "Contains: Tree Nuts",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 185, "protein_g": 6.5, "fat_g": 15.0, "carbs_g": 6.0, "fiber_g": 3.5},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-COK-001",
            "name": "Coconut Cookies",
            "category": "cookies",
            "price_inr": Decimal("129.00"),
            "ingredients": "Desiccated Coconut, Jaggery, Rice Flour, Cold-Pressed Coconut Oil",
            "allergens": "None",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 145, "protein_g": 2.2, "fat_g": 7.5, "carbs_g": 18.0, "fiber_g": 2.0},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-COK-002",
            "name": "Ragi Choco Cookies",
            "category": "cookies",
            "price_inr": Decimal("149.00"),
            "ingredients": "Ragi Flour, Whole Wheat Flour, Butter, Cocoa Powder, Jaggery",
            "allergens": "Contains: Gluten, Milk",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 150, "protein_g": 3.0, "fat_g": 6.5, "carbs_g": 20.0, "fiber_g": 2.6},
            "is_vegan": False,
            "is_gluten_free": False,
        },
        {
            "sku_id": "SKU-COK-003",
            "name": "Almond Butter Cookies",
            "category": "cookies",
            "price_inr": Decimal("159.00"),
            "ingredients": "Almond Butter, Whole Wheat Flour, Coconut Sugar, Vanilla Extract",
            "allergens": "Contains: Tree Nuts, Gluten",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 160, "protein_g": 4.0, "fat_g": 8.5, "carbs_g": 17.0, "fiber_g": 2.3},
            "is_vegan": True,
            "is_gluten_free": False,
        },
        {
            "sku_id": "SKU-COK-004",
            "name": "Protein Bites — Peanut Butter",
            "category": "cookies",
            "price_inr": Decimal("199.00"),
            "ingredients": "Peanut Butter, Pea Protein, Dates, Chia Seeds, Cocoa Nibs",
            "allergens": "Contains: Peanuts",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 175, "protein_g": 10.0, "fat_g": 8.0, "carbs_g": 15.0, "fiber_g": 3.1},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-COK-005",
            "name": "Protein Bites — Cocoa",
            "category": "cookies",
            "price_inr": Decimal("199.00"),
            "ingredients": "Whey Protein, Cocoa Powder, Dates, Milk Solids, Sunflower Oil",
            "allergens": "Contains: Milk",
            "shelf_life_days": 180,
            "nutrition_json": {"calories": 170, "protein_g": 11.0, "fat_g": 6.5, "carbs_g": 16.0, "fiber_g": 2.8},
            "is_vegan": False,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-GRN-001",
            "name": "Honey Oats Granola",
            "category": "granola",
            "price_inr": Decimal("299.00"),
            "ingredients": "Rolled Oats, Wild Honey, Almonds, Pumpkin Seeds, Sunflower Oil",
            "allergens": "Contains: Gluten, Tree Nuts",
            "shelf_life_days": 240,
            "nutrition_json": {"calories": 190, "protein_g": 5.5, "fat_g": 7.0, "carbs_g": 27.0, "fiber_g": 3.8},
            "is_vegan": False,
            "is_gluten_free": False,
        },
        {
            "sku_id": "SKU-GRN-002",
            "name": "Chocolate Crunch Granola",
            "category": "granola",
            "price_inr": Decimal("329.00"),
            "ingredients": "Rolled Oats, Dark Chocolate Chunks, Milk Solids, Almonds, Jaggery",
            "allergens": "Contains: Gluten, Milk, Tree Nuts",
            "shelf_life_days": 240,
            "nutrition_json": {"calories": 205, "protein_g": 5.8, "fat_g": 8.5, "carbs_g": 28.0, "fiber_g": 4.0},
            "is_vegan": False,
            "is_gluten_free": False,
        },
        {
            "sku_id": "SKU-GRN-003",
            "name": "Berry Mix Granola",
            "category": "granola",
            "price_inr": Decimal("319.00"),
            "ingredients": "Rolled Oats, Freeze-Dried Strawberries, Cranberries, Almonds, Maple Syrup",
            "allergens": "Contains: Gluten, Tree Nuts",
            "shelf_life_days": 240,
            "nutrition_json": {"calories": 185, "protein_g": 5.0, "fat_g": 6.2, "carbs_g": 27.5, "fiber_g": 4.2},
            "is_vegan": True,
            "is_gluten_free": False,
        },
        {
            "sku_id": "SKU-SED-001",
            "name": "Roasted Flax Seeds",
            "category": "seeds",
            "price_inr": Decimal("179.00"),
            "ingredients": "100% Roasted Flax Seeds, Pink Salt",
            "allergens": "None",
            "shelf_life_days": 365,
            "nutrition_json": {"calories": 150, "protein_g": 5.2, "fat_g": 11.8, "carbs_g": 8.0, "fiber_g": 7.6},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-SED-002",
            "name": "Pumpkin Seeds — Lightly Salted",
            "category": "seeds",
            "price_inr": Decimal("249.00"),
            "ingredients": "Raw Pumpkin Seeds, Himalayan Pink Salt",
            "allergens": "None",
            "shelf_life_days": 365,
            "nutrition_json": {"calories": 165, "protein_g": 8.5, "fat_g": 13.5, "carbs_g": 4.2, "fiber_g": 1.8},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-SED-003",
            "name": "Sunflower Seeds Mix",
            "category": "seeds",
            "price_inr": Decimal("199.00"),
            "ingredients": "Roasted Sunflower Seeds, Black Pepper, Sea Salt",
            "allergens": "None",
            "shelf_life_days": 365,
            "nutrition_json": {"calories": 160, "protein_g": 5.8, "fat_g": 14.0, "carbs_g": 5.5, "fiber_g": 2.4},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-SED-004",
            "name": "Chia Seeds — Raw",
            "category": "seeds",
            "price_inr": Decimal("229.00"),
            "ingredients": "100% Raw Organic Chia Seeds",
            "allergens": "None",
            "shelf_life_days": 365,
            "nutrition_json": {"calories": 138, "protein_g": 4.7, "fat_g": 8.7, "carbs_g": 12.0, "fiber_g": 9.8},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-DRF-001",
            "name": "Dried Mango Slices",
            "category": "dried_fruits",
            "price_inr": Decimal("169.00"),
            "ingredients": "Alphonso Mango Slices, Lemon Juice",
            "allergens": "None",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 125, "protein_g": 1.0, "fat_g": 0.4, "carbs_g": 30.0, "fiber_g": 2.1},
            "is_vegan": True,
            "is_gluten_free": True,
        },
        {
            "sku_id": "SKU-DRF-002",
            "name": "Freeze-Dried Strawberry Crisps",
            "category": "dried_fruits",
            "price_inr": Decimal("219.00"),
            "ingredients": "100% Whole Strawberries",
            "allergens": "None",
            "shelf_life_days": 270,
            "nutrition_json": {"calories": 95, "protein_g": 1.5, "fat_g": 0.5, "carbs_g": 21.0, "fiber_g": 4.5},
            "is_vegan": True,
            "is_gluten_free": True,
        },
    ]


def build_users(password_hash: str) -> list[dict]:
    return [
        {"name": "Priya Sharma", "email": "priya@example.com", "phone": "+919876543201", "tier": "repeat_buyer", "password_hash": password_hash},
        {"name": "Rahul Verma", "email": "rahul@example.com", "phone": "+919876543202", "tier": "standard", "password_hash": password_hash},
        {"name": "Ananya Gupta", "email": "ananya@example.com", "phone": "+919876543203", "tier": "standard", "password_hash": password_hash},
        {"name": "Vikram Patel", "email": "vikram@example.com", "phone": "+919876543204", "tier": "repeat_buyer", "password_hash": password_hash},
        {"name": "Meera Reddy", "email": "meera@example.com", "phone": "+919876543205", "tier": "standard", "password_hash": password_hash},
        {"name": "Arjun Singh", "email": "arjun@example.com", "phone": "+919876543206", "tier": "standard", "password_hash": password_hash},
        {"name": "Deepika Nair", "email": "deepika@example.com", "phone": "+919876543207", "tier": "repeat_buyer", "password_hash": password_hash},
        {"name": "Karan Mehta", "email": "karan@example.com", "phone": "+919876543208", "tier": "standard", "password_hash": password_hash},
        {"name": "Sneha Joshi", "email": "sneha@example.com", "phone": "+919876543209", "tier": "standard", "password_hash": password_hash},
        {"name": "Amit Kumar", "email": "amit@example.com", "phone": "+919876543210", "tier": "repeat_buyer", "password_hash": password_hash},
        {"name": "Riya Banerjee", "email": "riya@example.com", "phone": "+919876543211", "tier": "standard", "password_hash": password_hash},
        {"name": "Nikhil Agarwal", "email": "nikhil@example.com", "phone": "+919876543212", "tier": "standard", "password_hash": password_hash},
    ]


def seed():
    engine = create_engine(DATABASE_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)
    session = Session()

    now = datetime.now(timezone.utc)
    pw_hash = hash_password("test1234")

    products_data = build_products()
    product_map = {}
    for p in products_data:
        prod = Product(**p)
        session.add(prod)
        product_map[p["sku_id"]] = prod

    users_data = build_users(pw_hash)
    user_map = {}
    for u in users_data:
        user = User(**u)
        session.add(user)
        user_map[u["email"]] = user

    session.flush()

    addresses = {
        "priya@example.com": "Flat 402, Sea Breeze Apts, Bandra West, Mumbai 400050",
        "rahul@example.com": "B-14, Lajpat Nagar II, New Delhi 110024",
        "ananya@example.com": "21, Indiranagar 100ft Rd, Bengaluru 560038",
        "vikram@example.com": "18, Satellite Road, Ahmedabad 380015",
        "meera@example.com": "Plot 9, Jubilee Hills, Hyderabad 500033",
        "arjun@example.com": "45, Civil Lines, Jaipur 302006",
        "deepika@example.com": "12, Panampilly Nagar, Kochi 682036",
        "karan@example.com": "303, Koregaon Park, Pune 411001",
        "sneha@example.com": "78, Kothrud Main Rd, Pune 411038",
        "amit@example.com": "11, Sector 18, Noida 201301",
        "riya@example.com": "55, Salt Lake Sector V, Kolkata 700091",
        "nikhil@example.com": "88, Gomti Nagar, Lucknow 226010",
    }

    orders_spec = [
        ("ORD-1001", "priya@example.com", "PLACED", timedelta(hours=2), None, Decimal("349.00"), "UPI", "PAID", [("SKU-MKH-001", 1), ("SKU-CHP-001", 1)]),
        ("ORD-1002", "priya@example.com", "IN_TRANSIT", timedelta(days=3), None, Decimal("598.00"), "CARD", "PAID", [("SKU-TRL-001", 1), ("SKU-SED-002", 1)]),
        ("ORD-1003", "priya@example.com", "DELIVERED", timedelta(days=3), timedelta(hours=20), Decimal("420.00"), "UPI", "PAID", [("SKU-COK-004", 1), ("SKU-SED-004", 1)]),
        ("ORD-1004", "priya@example.com", "DELIVERED", timedelta(days=8), timedelta(days=6), Decimal("890.00"), "CARD", "PAID", [("SKU-GRN-001", 2), ("SKU-TRL-003", 1)]),
        ("ORD-1005", "rahul@example.com", "CONFIRMED", timedelta(hours=6), None, Decimal("447.00"), "UPI", "PAID", [("SKU-MKH-002", 1), ("SKU-CHP-003", 1), ("SKU-CHP-004", 1)]),
        ("ORD-1006", "rahul@example.com", "PACKED", timedelta(days=1), None, Decimal("528.00"), "CARD", "PAID", [("SKU-TRL-002", 1), ("SKU-SED-001", 1)]),
        ("ORD-1007", "rahul@example.com", "DELIVERED", timedelta(days=7), timedelta(days=5), Decimal("299.00"), "COD", "PAID", [("SKU-GRN-001", 1)]),
        ("ORD-1008", "ananya@example.com", "DELIVERED", timedelta(days=3), timedelta(hours=30), Decimal("248.00"), "UPI", "PAID", [("SKU-COK-001", 1), ("SKU-DRF-001", 1)]),
        ("ORD-1009", "ananya@example.com", "IN_TRANSIT", timedelta(days=2), None, Decimal("378.00"), "CARD", "PAID", [("SKU-MKH-003", 2)]),
        ("ORD-1010", "ananya@example.com", "PLACED", timedelta(hours=1), None, Decimal("169.00"), "UPI", "PAID", [("SKU-CHP-003", 1)]),
        ("ORD-1011", "vikram@example.com", "CANCELLED", timedelta(days=5), None, Decimal("349.00"), "UPI", "REFUNDED", [("SKU-TRL-004", 1)]),
        ("ORD-1012", "vikram@example.com", "DELIVERED", timedelta(days=3), timedelta(days=1), Decimal("1200.00"), "CARD", "PAID", [("SKU-GRN-002", 2), ("SKU-TRL-001", 1), ("SKU-BAR-002", 1)]),
        ("ORD-1013", "vikram@example.com", "PLACED", timedelta(hours=3), None, Decimal("520.00"), "COD", "PENDING", [("SKU-BAR-004", 2), ("SKU-SED-002", 1)]),
        ("ORD-1014", "vikram@example.com", "IN_TRANSIT", timedelta(days=4), None, Decimal("657.00"), "CARD", "PAID", [("SKU-GRN-003", 1), ("SKU-TRL-003", 1)]),
        ("ORD-1015", "meera@example.com", "DELIVERED", timedelta(days=15), timedelta(days=12), Decimal("398.00"), "UPI", "PAID", [("SKU-CHP-002", 2), ("SKU-MKH-004", 1)]),
        ("ORD-1016", "meera@example.com", "DELIVERED", timedelta(days=20), timedelta(days=18), Decimal("258.00"), "CARD", "PAID", [("SKU-COK-002", 1), ("SKU-COK-005", 1)]),
        ("ORD-1017", "meera@example.com", "DELIVERED", timedelta(days=10), timedelta(days=8), Decimal("549.00"), "COD", "PAID", [("SKU-SED-003", 1), ("SKU-TRL-001", 1)]),
        ("ORD-1018", "arjun@example.com", "PLACED", timedelta(minutes=30), None, Decimal("199.00"), "UPI", "PAID", [("SKU-MKH-001", 1)]),
        ("ORD-1019", "deepika@example.com", "DELIVERED", timedelta(days=3), timedelta(hours=18), Decimal("328.00"), "UPI", "PAID", [("SKU-BAR-001", 2), ("SKU-BAR-003", 1), ("SKU-CHP-001", 1)]),
        ("ORD-1020", "deepika@example.com", "DELIVERED", timedelta(days=4), timedelta(hours=36), Decimal("199.00"), "CARD", "PAID", [("SKU-MKH-005", 1)]),
        ("ORD-1021", "deepika@example.com", "IN_TRANSIT", timedelta(days=2), None, Decimal("679.00"), "CARD", "PAID", [("SKU-GRN-002", 1), ("SKU-TRL-004", 1)]),
        ("ORD-1022", "deepika@example.com", "CONFIRMED", timedelta(hours=4), None, Decimal("298.00"), "UPI", "PAID", [("SKU-DRF-002", 1), ("SKU-COK-001", 1)]),
        ("ORD-1023", "karan@example.com", "PLACED", timedelta(hours=1), None, Decimal("448.00"), "COD", "PENDING", [("SKU-COK-003", 2), ("SKU-SED-001", 1)]),
        ("ORD-1024", "karan@example.com", "DELIVERED", timedelta(days=3), timedelta(days=1), Decimal("349.00"), "COD", "PAID", [("SKU-TRL-001", 1)]),
        ("ORD-1025", "karan@example.com", "IN_TRANSIT", timedelta(days=3), None, Decimal("199.00"), "COD", "PENDING", [("SKU-CHP-005", 1)]),
        ("ORD-1026", "sneha@example.com", "DELIVERED", timedelta(days=3), timedelta(hours=22), Decimal("149.00"), "UPI", "PAID", [("SKU-CHP-001", 1)]),
        ("ORD-1027", "sneha@example.com", "DELIVERED", timedelta(days=4), timedelta(hours=40), Decimal("89.00"), "UPI", "PAID", [("SKU-BAR-001", 1)]),
        ("ORD-1028", "sneha@example.com", "PLACED", timedelta(minutes=45), None, Decimal("318.00"), "CARD", "PAID", [("SKU-CHP-004", 2)]),
        ("ORD-1029", "sneha@example.com", "CONFIRMED", timedelta(hours=5), None, Decimal("199.00"), "UPI", "PAID", [("SKU-BAR-002", 1), ("SKU-BAR-003", 1)]),
        ("ORD-1030", "amit@example.com", "DELIVERED", timedelta(days=3), timedelta(hours=18), Decimal("1580.00"), "CARD", "PAID", [("SKU-TRL-001", 2), ("SKU-GRN-001", 2), ("SKU-BAR-002", 3)]),
        ("ORD-1031", "amit@example.com", "IN_TRANSIT", timedelta(days=2), None, Decimal("920.00"), "CARD", "PAID", [("SKU-TRL-004", 1), ("SKU-TRL-003", 1), ("SKU-GRN-003", 1)]),
        ("ORD-1032", "riya@example.com", "DELIVERED", timedelta(days=3), timedelta(hours=28), Decimal("378.00"), "UPI", "PAID", [("SKU-MKH-003", 2)]),
        ("ORD-1033", "riya@example.com", "PLACED", timedelta(hours=2), None, Decimal("269.00"), "UPI", "PAID", [("SKU-SED-002", 1)]),
        ("ORD-1034", "nikhil@example.com", "PLACED", timedelta(hours=1), None, Decimal("398.00"), "CARD", "PAID", [("SKU-MKH-004", 2)]),
        ("ORD-1035", "nikhil@example.com", "PACKED", timedelta(days=1), None, Decimal("328.00"), "UPI", "PAID", [("SKU-BAR-001", 2), ("SKU-BAR-003", 1)]),
        ("ORD-1036", "nikhil@example.com", "DELIVERED", timedelta(days=5), timedelta(hours=60), Decimal("448.00"), "COD", "PAID", [("SKU-TRL-002", 1), ("SKU-CHP-001", 1)]),
        ("ORD-1037", "priya@example.com", "CONFIRMED", timedelta(hours=4), None, Decimal("278.00"), "CARD", "PAID", [("SKU-CHP-002", 1), ("SKU-COK-001", 1)]),
        ("ORD-1038", "rahul@example.com", "IN_TRANSIT", timedelta(days=3), None, Decimal("418.00"), "UPI", "PAID", [("SKU-MKH-001", 1), ("SKU-DRF-002", 1)]),
        ("ORD-1039", "ananya@example.com", "DELIVERED", timedelta(days=12), timedelta(days=10), Decimal("199.00"), "UPI", "PAID", [("SKU-MKH-001", 1)]),
        ("ORD-1040", "vikram@example.com", "DELIVERED", timedelta(days=4), timedelta(hours=38), Decimal("468.00"), "UPI", "PAID", [("SKU-SED-002", 1), ("SKU-DRF-002", 1)]),
        ("ORD-1041", "priya@example.com", "PACKED", timedelta(hours=12), None, Decimal("519.00"), "UPI", "PAID", [("SKU-TRL-002", 1), ("SKU-DRF-002", 1)]),
        ("ORD-1042", "sneha@example.com", "DELIVERED", timedelta(days=5), timedelta(days=3), Decimal("199.00"), "CARD", "PAID", [("SKU-COK-004", 1)]),
        ("ORD-1043", "deepika@example.com", "DELIVERED", timedelta(days=10), timedelta(days=9), Decimal("299.00"), "UPI", "PAID", [("SKU-TRL-002", 1)]),
        ("ORD-1044", "karan@example.com", "CONFIRMED", timedelta(hours=2), None, Decimal("338.00"), "COD", "PENDING", [("SKU-CHP-003", 2)]),
    ]

    carriers = ["Delhivery", "Bluedart", "Shiprocket"]
    hubs = [
        "Mumbai Sort Centre",
        "Delhi Distribution Hub",
        "Bengaluru Fulfilment Hub",
        "Pune Central Hub",
        "Hyderabad Regional Hub",
    ]

    shipment_idx = 1
    for idx, (oid, email, status, created_ago, delivered_ago, total, pay_method, pay_status, items) in enumerate(orders_spec):
        created_at = now - created_ago
        delivered_at = (now - delivered_ago) if delivered_ago is not None else None
        updated_at = delivered_at or (created_at + timedelta(hours=1))

        order = Order(
            order_id=oid,
            user_id=user_map[email].user_id,
            status=status,
            total_amount_inr=total,
            payment_method=pay_method,
            payment_status=pay_status,
            shipping_address=addresses[email],
            created_at=created_at,
            updated_at=updated_at,
            delivered_at=delivered_at,
        )
        session.add(order)

        for sku_id, qty in items:
            item = OrderItem(
                order_id=oid,
                sku_id=sku_id,
                quantity=qty,
                unit_price_inr=product_map[sku_id].price_inr,
            )
            session.add(item)

        if status in ("CONFIRMED", "PACKED", "IN_TRANSIT", "DELIVERED"):
            carrier = carriers[idx % len(carriers)]
            hub = hubs[idx % len(hubs)]
            delay_reason = None

            if oid == "ORD-1002":
                carrier = "Delhivery"
                hub = "Mumbai Sort Centre"
                delay_reason = "Weather disruption at sort facility"
            elif oid == "ORD-1038":
                carrier = "Bluedart"
                hub = "Delhi Distribution Hub"
                delay_reason = "Address verification pending with courier"

            eta_date = (delivered_at.date() if delivered_at else (now + timedelta(days=2)).date())
            shipment = Shipment(
                shipment_id=f"SHP-{2000 + shipment_idx}",
                order_id=oid,
                carrier=carrier,
                awb_number=f"AWB{780000 + shipment_idx}",
                current_hub=hub,
                eta=eta_date,
                last_updated_at=updated_at,
                delay_reason=delay_reason,
            )
            session.add(shipment)
            shipment_idx += 1

    ticket = SupportTicket(
        ticket_id="TKT-3001",
        order_id="ORD-1019",
        user_id=user_map["deepika@example.com"].user_id,
        ticket_type="REFUND",
        reason="One protein bar was missing from the delivered box",
        affected_sku_ids=["SKU-BAR-003"],
        amount_inr=Decimal("99.00"),
        status="OPEN",
        idempotency_key="ORD-1019_REFUND",
        created_at=now - timedelta(hours=6),
    )
    session.add(ticket)

    session.commit()
    session.close()
    print(f"Seeded {len(products_data)} products, {len(users_data)} users, {len(orders_spec)} orders, {shipment_idx - 1} shipments, and 1 ticket.")


if __name__ == "__main__":
    seed()
