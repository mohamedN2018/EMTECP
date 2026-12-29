"""Ready-made store templates offered by the store-creation wizard.

A template only pre-fills: an accent colour and starter categories. The seller
can change everything afterwards.
"""

from __future__ import annotations

STORE_TEMPLATES: dict[str, dict] = {
    "fashion": {
        "label": "أزياء وملابس",
        "label_en": "Fashion",
        "accent_color": "#B4235A",
        "categories": [("ملابس رجالي", "Men"), ("ملابس حريمي", "Women"), ("أحذية", "Shoes")],
    },
    "electronics": {
        "label": "إلكترونيات",
        "label_en": "Electronics",
        "accent_color": "#1D4ED8",
        "categories": [
            ("موبايلات", "Phones"),
            ("كمبيوتر", "Computers"),
            ("سماعات وصوتيات", "Audio"),
        ],
    },
    "grocery": {
        "label": "بقالة وأطعمة",
        "label_en": "Grocery",
        "accent_color": "#2F7D32",
        "categories": [("مشروبات", "Drinks"), ("مؤن المطبخ", "Pantry"), ("حلويات", "Sweets")],
    },
    "beauty": {
        "label": "جمال وعناية",
        "label_en": "Beauty",
        "accent_color": "#9D3C8B",
        "categories": [("عناية بالبشرة", "Skincare"), ("عطور", "Perfumes"), ("شعر", "Hair")],
    },
    "home": {
        "label": "منزل ومطبخ",
        "label_en": "Home & kitchen",
        "accent_color": "#A3541C",
        "categories": [("أدوات مطبخ", "Kitchenware"), ("ديكور", "Decor"), ("إضاءة", "Lighting")],
    },
    "kids": {
        "label": "أطفال وألعاب",
        "label_en": "Kids & toys",
        "accent_color": "#C2570C",
        "categories": [("ألعاب", "Toys"), ("كتب أطفال", "Kids books"), ("مستلزمات", "Essentials")],
    },
    "sports": {
        "label": "رياضة ولياقة",
        "label_en": "Sports",
        "accent_color": "#0F766E",
        "categories": [("معدات", "Equipment"), ("ملابس رياضية", "Sportswear")],
    },
    "general": {
        "label": "متجر عام",
        "label_en": "General store",
        "accent_color": "#E60000",
        "categories": [],
    },
}

BUSINESS_TYPES = [(key, tpl["label_en"]) for key, tpl in STORE_TEMPLATES.items()]
