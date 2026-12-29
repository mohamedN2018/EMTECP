"""Demo marketplace content: ten Egyptian stores and their products.

Pictures live next to this file in ``images/`` (sources: docs/IMAGE_CREDITS.md).
A product row is::

    (key, name, name_en, price, was_price | None, description, description_en, extra_pictures)

``key`` is both the picture name (``images/<key>.webp``) and the SKU.
"""

from __future__ import annotations

SHIPPING = "بنجهّز الطلب خلال يوم عمل، والتوصيل من 2 إلى 5 أيام حسب المحافظة."
RETURNS = "تقدر ترجّع المنتج خلال 14 يوم من الاستلام بحالته الأصلية ومعاه الفاتورة."

STORES = [
    {
        "slug": "techzone",
        "name": "تك زون",
        "name_en": "TechZone",
        "type": "electronics",
        "accent": "#1D4ED8",
        "city": "القاهرة",
        "verified": True,
        "tagline": "كل اللي مكتبك محتاجه",
        "tagline_en": "Everything your desk needs",
        "description": "أجهزة وإكسسوارات كمبيوتر وصوتيات مختارة للشغل والألعاب.",
        "description_en": "Hand-picked computer gear and audio for work and play.",
        "categories": {
            ("كمبيوتر", "Computers"): [
                ("laptop", "لابتوب نحيف 14 بوصة", "Slim 14-inch Laptop", 32500, 35900, "شاشة 14 بوصة بحواف رفيعة ووزن خفيف، مناسب للشغل والدراسة.", "A light 14-inch laptop with slim bezels for work and study.", []),
                ("monitor", "شاشة مكتبية 27 بوصة", "27-inch Desktop Monitor", 9800, None, "شاشة 27 بوصة بألوان واضحة وقاعدة معدن ثابتة.", "A 27-inch display with clear colours on a solid metal stand.", []),
                ("monitor-2", "شاشة عريضة بحامل", "Widescreen Monitor", 7200, 7900, "شاشة عريضة بحواف رفيعة، مناسبة للمكتب والأفلام.", "A slim-bezel widescreen for work and films.", []),
                ("keyboard", "كيبورد ميكانيكال مدمج", "Compact Mechanical Keyboard", 2450, 2900, "كيبورد ميكانيكال بحجم مدمج وأزرار مريحة في الكتابة الطويلة.", "A compact mechanical keyboard that stays comfortable for long typing.", []),
                ("keyboard-2", "كيبورد ميكانيكال ملوّن", "Colourful Mechanical Keyboard", 2650, None, "أزرار ملوّنة تدّي للمكتب روح مختلفة.", "Coloured keycaps that brighten up a desk.", []),
                ("mouse", "ماوس ألعاب لاسلكي", "Wireless Gaming Mouse", 1350, None, "ماوس لاسلكي خفيف بتصميم متماثل واستجابة سريعة.", "A light, symmetrical wireless mouse with a fast response.", []),
                ("webcam", "كاميرا ويب للبث", "Streaming Webcam", 2100, 2500, "كاميرا ويب بحامل للشاشة، مناسبة للاجتماعات والبث.", "A monitor-mounted webcam for meetings and streaming.", []),
                ("harddrive", "هارد ديسك داخلي 1 تيرا", "1TB Internal Hard Drive", 1750, None, "مساحة 1 تيرابايت لتخزين ملفاتك ونسخك الاحتياطية.", "1TB of space for your files and backups.", []),
            ],
            ("صوتيات", "Audio"): [
                ("headphones", "سماعة رأس لاسلكية", "Wireless Headphones", 2850, 3400, "سماعة فوق الأذن بعزل مريح وبطارية تكفي اليوم كله.", "Over-ear headphones with a comfortable seal and all-day battery.", []),
                ("headphones-2", "سماعة رأس سلكية", "Wired Headphones", 950, None, "صوت متوازن وكابل طويل من غير شحن.", "Balanced sound on a long cable, no charging needed.", []),
                ("earbuds", "سماعات أذن بعلبة شحن", "True Wireless Earbuds", 1900, None, "سماعات صغيرة بعلبة شحن تدخل الجيب.", "Small earbuds with a pocketable charging case.", []),
                ("speaker", "سماعة بلوتوث محمولة", "Portable Bluetooth Speaker", 1650, 1950, "صوت قوي وإضاءة ملوّنة لأي قعدة أو رحلة.", "Big sound and coloured lights for any gathering or trip.", []),
            ],
            ("إكسسوارات وموبايل", "Mobile & accessories"): [
                ("smartwatch", "ساعة ذكية", "Smart Watch", 4200, 4900, "متابعة النشاط والإشعارات من على إيدك.", "Track activity and see notifications on your wrist.", []),
                ("smartwatch-2", "ساعة ذكية مربعة", "Square Smart Watch", 5600, None, "شاشة كبيرة مربعة وسوار سيليكون مريح.", "A large square screen on a soft silicone strap.", []),
                ("powerbank", "باور بانك 10000", "10,000mAh Power Bank", 780, None, "باور بانك معدن رفيع يشحن موبايلك أكتر من مرة.", "A slim metal power bank that recharges your phone more than once.", []),
                ("charger", "شاحن لابتوب بكابل", "Laptop Charger with Cable", 1150, None, "شاحن بكابل طويل مناسب للمكتب والسفر.", "A charger with a long cable for the desk or travel.", []),
                ("phonecase", "جراب موبايل بملمس جلد", "Textured Phone Case", 320, 420, "جراب بملمس بارز وحماية للكاميرا.", "A textured case with a raised camera edge.", []),
                ("controller", "ذراع ألعاب لاسلكي", "Wireless Game Controller", 2300, None, "ذراع لاسلكي بقبضة مريحة للجلسات الطويلة.", "A wireless controller with a comfortable grip.", []),
            ],
        },
    },
    {
        "slug": "anaqa",
        "name": "أناقة",
        "name_en": "Anaqa",
        "type": "fashion",
        "accent": "#B4235A",
        "city": "الإسكندرية",
        "verified": True,
        "tagline": "لبس يعيش معاك",
        "tagline_en": "Clothes that last",
        "description": "ملابس وإكسسوارات بخامات كويسة وقصّات سهلة تتلبس كل يوم.",
        "description_en": "Well-made clothes and accessories in easy everyday cuts.",
        "categories": {
            ("ملابس", "Clothing"): [
                ("tshirt", "تيشيرت قطن أبيض", "White Cotton T-Shirt", 390, None, "قطن 100% بقصّة مريحة تنفع مع أي حاجة.", "100% cotton in a relaxed cut that goes with anything.", []),
                ("denimjacket", "جاكيت جينز", "Denim Jacket", 1450, 1750, "جاكيت جينز كلاسيك بغسلة فاتحة.", "A classic light-wash denim jacket.", []),
                ("bomber", "جاكيت خفيف طوبي", "Light Bomber Jacket", 1290, None, "جاكيت خفيف للخريف بلون طوبي وسوستة كاملة.", "A light autumn jacket in brick red with a full zip.", []),
                ("sweatshirt", "سويت شيرت قطن", "Cotton Sweatshirt", 790, 950, "سويت شيرت ناعم من جوه بلون أبيض سادة.", "A plain white sweatshirt with a soft inside.", []),
                ("chinos", "بنطلون تشينو بيج", "Beige Chino Trousers", 890, None, "تشينو بقصّة مستقيمة مناسب للشغل والخروج.", "Straight-cut chinos for work or going out.", []),
                ("dress", "فستان أحمر منقوش", "Red Patterned Dress", 1350, 1600, "فستان صيفي بحزام وسط ونقشة هادية.", "A belted summer dress with a subtle pattern.", []),
                ("dress-2", "فستان أبيض بورد", "White Floral Dress", 1250, None, "فستان خفيف بنقشة ورد للصيف والبحر.", "A light floral dress for summer and the sea.", []),
            ],
            ("أحذية وشنط", "Shoes & bags"): [
                ("boots", "بوت جلد بني", "Brown Leather Boots", 2350, 2800, "بوت برباط من جلد بني ونعل ثابت.", "Lace-up brown leather boots with a sturdy sole.", []),
                ("suedeshoes", "حذاء شمواه أخضر", "Green Suede Shoes", 1690, None, "حذاء شمواه بلون أخضر مميز ونعل خفيف.", "Suede shoes in a distinctive green with a light sole.", []),
                ("handbag", "شنطة يد برتقالي", "Orange Handbag", 1850, 2200, "شنطة يد مهيكلة بقفل معدن ويد ثابتة.", "A structured handbag with a metal clasp and top handle.", []),
                ("backpack", "شنطة ظهر كحلي", "Navy Backpack", 1100, None, "شنطة ظهر بسيطة تسع لابتوب 15 بوصة.", "A simple backpack that fits a 15-inch laptop.", []),
            ],
            ("إكسسوارات", "Accessories"): [
                ("sunglasses", "نظارة شمس دائرية", "Round Sunglasses", 650, 820, "إطار معدن رفيع وعدسات خضرا.", "A thin metal frame with green lenses.", []),
                ("wallet", "محفظة جلد", "Leather Wallet", 520, None, "محفظة جلد مطوية بجيوب للكروت.", "A folded leather wallet with card slots.", []),
                ("belt", "حزام جلد عريض", "Leather Belt", 430, None, "حزام جلد بلون عسلي وإبزيم معدن.", "A tan leather belt with a metal buckle.", []),
                ("cap", "كاب رمادي", "Washed Grey Cap", 280, 350, "كاب قطن مغسول بمقاس قابل للتعديل.", "A washed cotton cap with an adjustable strap.", []),
                ("scarves", "كوفيه صوف", "Wool Scarf", 460, None, "كوفيه منسوجة تدفّي في الشتا، بألوان مختلفة.", "A warm knitted scarf in several colours.", []),
            ],
        },
    },
    {
        "slug": "beit-eldiar",
        "name": "بيت الديار",
        "name_en": "Beit El Diar",
        "type": "home",
        "accent": "#A3541C",
        "city": "الجيزة",
        "verified": True,
        "tagline": "أثاث وديكور يدفّي البيت",
        "tagline_en": "Furniture and decor that warm a home",
        "description": "قطع أثاث وإضاءة وديكور بخطوط هادية تناسب بيوتنا.",
        "description_en": "Furniture, lighting and decor with calm lines.",
        "categories": {
            ("أثاث", "Furniture"): [
                ("sofa", "كنبة مخمل خضرا", "Green Velvet Sofa", 18900, 21500, "كنبة 3 أفراد بقماش مخمل وأرجل خشب.", "A three-seat velvet sofa on wooden legs.", []),
                ("chair", "كرسي سفرة رمادي", "Grey Dining Chair", 2650, None, "كرسي منجّد بظهر عالي وأرجل خشب زان.", "An upholstered high-back chair with wooden legs.", []),
                ("armchair", "فوتيه أصفر", "Yellow Armchair", 7400, 8300, "فوتيه مفرد بلون أصفر يدّي روح للركن.", "A single yellow armchair that brings a corner to life.", []),
            ],
            ("إضاءة وديكور", "Lighting & decor"): [
                ("desklamp", "أباجورة مكتب", "Desk Lamp", 890, None, "أباجورة معدن بذراع متحرك للقراءة والشغل.", "A metal lamp with an adjustable arm for reading and work.", []),
                ("pendant", "نجفة معلّقة بيضا", "White Pendant Lamp", 1250, 1500, "وحدة إضاءة معلّقة بسيطة فوق السفرة أو المطبخ.", "A simple pendant for over the table or counter.", []),
                ("bulb", "لمبة ليد", "LED Bulb", 85, None, "لمبة ليد موفّرة بقاعدة قياسية.", "An energy-saving LED bulb with a standard base.", []),
                ("vase", "فازة سيراميك", "Ceramic Vase", 640, None, "فازة بيضا بملمس طبيعي للزرع والورد الجاف.", "A white textured vase for greenery or dried flowers.", []),
                ("candle", "شمعة معطّرة", "Scented Candle", 260, 320, "شمعة في كوباية زجاج برائحة هادية.", "A softly scented candle in a glass jar.", []),
                ("plant", "نبات صبار بالأصيص", "Potted Succulent", 220, None, "نبات سهل العناية في أصيص نعناعي.", "An easy-care plant in a mint pot.", []),
                ("plant-2", "صبّارة في أصيص فخار", "Cactus in a Clay Pot", 180, None, "صبّارة صغيرة محتاجة مياه قليلة.", "A small cactus that needs little water.", []),
            ],
        },
    },
    {
        "slug": "matbakh",
        "name": "مطبخ ستي",
        "name_en": "Matbakh Setti",
        "type": "home",
        "accent": "#9A3412",
        "city": "المنصورة",
        "verified": False,
        "tagline": "عدّة مطبخ تستحمل",
        "tagline_en": "Kitchen tools built to last",
        "description": "أدوات طبخ وتقديم عملية من غير تكلّف.",
        "description_en": "Practical cooking and serving pieces.",
        "categories": {
            ("أدوات مطبخ", "Kitchenware"): [
                ("pan", "طاسة بيد خشب", "Frying Pan with Wooden Handle", 780, 950, "طاسة سميكة بتوزيع حرارة متساوي ويد خشب.", "A heavy pan with even heat and a wooden handle.", []),
                ("knives", "طقم سكاكين بشنطة", "Knife Set with Roll", 2200, None, "سكاكين بأيد خشب ومسنّ وشنطة لف للحفظ.", "Wood-handled knives with a steel and a storage roll.", []),
                ("kettle", "برّاد شاي استانلس", "Steel Tea Kettle", 540, None, "برّاد كبير لعمل الشاي على النار.", "A large stovetop kettle for tea.", []),
                ("espresso", "ماكينة إسبريسو", "Espresso Machine", 8900, 9900, "ماكينة إسبريسو منزلية بذراع ومبخرة لبن.", "A home espresso machine with a milk steamer.", []),
            ],
            ("تقديم", "Tableware"): [
                ("plates", "طقم أطباق سيراميك", "Ceramic Plate Set", 1450, None, "أطباق وبولات بدرجات أزرق ورمادي.", "Plates and bowls in blues and greys.", []),
                ("bowls", "بولات ملوّنة", "Patterned Bowls", 380, 460, "بولات منقوشة للشوربة والسلطة.", "Patterned bowls for soup or salad.", []),
                ("mug", "ماج سيراميك أبيض", "White Ceramic Mug", 140, None, "ماج سادة بيد مريحة.", "A plain mug with a comfortable handle.", []),
            ],
            ("أجهزة منزلية", "Appliances"): [
                ("robotvacuum", "مكنسة روبوت", "Robot Vacuum", 7600, 8900, "مكنسة ذاتية الحركة للأرضيات الخشب والسيراميك.", "A self-driving vacuum for wood and tile floors.", []),
            ],
        },
    },
    {
        "slug": "qowa",
        "name": "قوة",
        "name_en": "Qowa Sports",
        "type": "sports",
        "accent": "#0F766E",
        "city": "القاهرة",
        "verified": True,
        "tagline": "ابدأ من البيت أو من الجبل",
        "tagline_en": "Start at home or on the mountain",
        "description": "معدات تمرين ورحلات للمبتدئ والمحترف.",
        "description_en": "Training and outdoor gear for every level.",
        "categories": {
            ("تمرين منزلي", "Home training"): [
                ("dumbbells", "زوج دمبلز سداسي", "Hex Dumbbell Pair", 1600, 1900, "دمبلز مطاط بشكل سداسي ومقبض معدن مانع للانزلاق.", "Rubber hex dumbbells with a non-slip metal grip.", []),
                ("yogamat", "سجادة يوجا", "Yoga Mat", 450, None, "سجادة مانعة للانزلاق بألوان مختلفة.", "A non-slip mat in several colours.", []),
                ("bottle", "زجاجة مياه حرارية", "Insulated Bottle", 390, 480, "زجاجة استانلس تحافظ على برودة المياه.", "A steel bottle that keeps water cold.", []),
                ("bottle-2", "زجاجة بملمس خشب", "Wood-finish Bottle", 420, None, "زجاجة معدن بشكل خشب وغطا محكم.", "A steel bottle with a wood look and a tight lid.", []),
            ],
            ("رحلات وعجل", "Outdoor & cycling"): [
                ("tent", "خيمة لشخصين", "Two-Person Tent", 3400, None, "خيمة سهلة الفرد ببطانة داخلية وأرضية معزولة.", "An easy-pitch tent with an inner lining.", []),
                ("hikingbag", "شنطة رحلات", "Hiking Backpack", 1750, 2050, "شنطة قماش سميك بأحزمة جلد وجيوب خارجية.", "A heavy canvas pack with leather straps and pockets.", []),
                ("bike", "عجلة طريق", "Road Bike", 12500, None, "عجلة بهيكل خفيف وسرج جلد للمدينة والطريق.", "A light bike with a leather saddle for city and road.", []),
            ],
        },
    },
    {
        "slug": "nadara",
        "name": "نضارة",
        "name_en": "Nadara",
        "type": "beauty",
        "accent": "#9D3C8B",
        "city": "القاهرة",
        "verified": False,
        "tagline": "عناية بسيطة كل يوم",
        "tagline_en": "Simple daily care",
        "description": "عناية بالبشرة والشعر ومكياج يومي.",
        "description_en": "Skincare, hair tools and everyday make-up.",
        "categories": {
            ("عناية بالبشرة", "Skincare"): [
                ("serum", "سيروم للوجه", "Face Serum", 480, 590, "سيروم خفيف بقطّارة، يتمص بسرعة.", "A light, fast-absorbing serum with a dropper.", []),
                ("soap", "صابون طبيعي", "Natural Soap Bars", 180, None, "قطع صابون يدوي بزيوت طبيعية.", "Handmade soap bars with natural oils.", []),
                ("toothbrush", "فرش أسنان بامبو", "Bamboo Toothbrushes", 150, None, "فرش بيد بامبو بدل البلاستيك.", "Toothbrushes with bamboo handles.", []),
            ],
            ("مكياج وعطور", "Make-up & perfume"): [
                ("makeupset", "طقم مكياج وفرش", "Make-up & Brush Set", 950, 1200, "روج وماسكرا وبودرة مع فرش ناعمة.", "Lipstick, mascara and powder with soft brushes.", []),
                ("palette", "باليت بودرة وظلال", "Face & Eye Palette", 620, None, "درجات هادية للاستخدام اليومي.", "Soft shades for everyday use.", []),
                ("perfume", "عطر عنبر", "Amber Perfume", 1350, 1550, "عطر دافي بثبات طويل.", "A warm, long-lasting scent.", []),
            ],
            ("أدوات شعر", "Hair tools"): [
                ("hairdryer", "سشوار فضي", "Silver Hair Dryer", 890, None, "سشوار خفيف بسرعتين وهواء بارد.", "A light two-speed dryer with a cool shot.", []),
                ("hairkit", "طقم تصفيف شعر", "Hair Styling Kit", 1650, 1950, "مكواة وفرش وسشوار في طقم واحد.", "Straightener, brushes and dryer in one kit.", []),
            ],
        },
    },
    {
        "slug": "raff",
        "name": "رفّ الكتب",
        "name_en": "Raff Books",
        "type": "general",
        "accent": "#7C2D12",
        "city": "طنطا",
        "verified": True,
        "tagline": "كتب وورق وموسيقى",
        "tagline_en": "Books, paper and music",
        "description": "كتب مستعملة بحالة ممتازة، أدوات كتابة، وفينيل.",
        "description_en": "Pre-loved books, stationery and vinyl.",
        "categories": {
            ("كتب", "Books"): [
                ("bookbundle", "باقة 5 كتب مستعملة", "Bundle of 5 Pre-loved Books", 350, 450, "خمس كتب نختارها لك من الروايات والسيرة.", "Five novels and memoirs picked for you.", []),
                ("magazines", "مجموعة كتب مصوّرة", "Illustrated Book Set", 420, None, "كتب صغيرة مصوّرة للقراءة الخفيفة.", "Small illustrated books for light reading.", []),
            ],
            ("أدوات كتابة", "Stationery"): [
                ("notebook", "كشكول سلك", "Spiral Notebook", 95, None, "ورق أبيض سميك مناسب للرسم والملاحظات.", "Thick white paper for notes and sketches.", []),
                ("pen", "قلم معدن", "Metal Pen", 240, 300, "قلم بجسم معدن وكتابة ناعمة.", "A metal-bodied pen that writes smoothly.", []),
                ("fountainpen", "قلم حبر سائل", "Fountain Pen", 680, None, "قلم حبر بسن معدن للخط والتوقيع.", "A metal-nib fountain pen for lettering.", []),
            ],
            ("موسيقى", "Music"): [
                ("turntable", "جرامافون فينيل", "Vinyl Turntable", 5400, 6200, "مشغّل أسطوانات بذراع متوازن.", "A record player with a balanced arm.", []),
                ("vinyl", "أسطوانات فينيل قديمة", "Vintage Vinyl Records", 290, None, "أسطوانات مستعملة مختارة بحالة جيدة.", "Selected second-hand records in good shape.", []),
            ],
        },
    },
    {
        "slug": "toyland",
        "name": "عالم اللعب",
        "name_en": "Toyland",
        "type": "kids",
        "accent": "#C2570C",
        "city": "الجيزة",
        "verified": True,
        "tagline": "لعب يعلّم ويفرّح",
        "tagline_en": "Toys that teach and delight",
        "description": "ألعاب تركيب وذكاء وفن لكل الأعمار.",
        "description_en": "Building, thinking and art toys for all ages.",
        "categories": {
            ("ألعاب تركيب", "Building toys"): [
                ("blocks", "مكعبات تركيب 500 قطعة", "500-Piece Building Blocks", 690, 850, "مكعبات ملوّنة تفتح باب الخيال.", "Colourful bricks for open-ended building.", []),
                ("train", "قطر خشب", "Wooden Train Set", 980, None, "قطر وقضبان وعربيات خشب.", "A wooden train with tracks and vehicles.", []),
                ("puzzle", "بازل 1000 قطعة", "1000-Piece Puzzle", 320, None, "بازل لتجمّع العيلة.", "A puzzle for the whole family.", []),
            ],
            ("ألعاب جماعية وفن", "Games & art"): [
                ("chess", "شطرنج خشب", "Wooden Chess Set", 750, 900, "رقعة وقطع خشب بحجم مناسب.", "A wooden board with well-sized pieces.", []),
                ("boardgame", "لعبة لوحية استراتيجية", "Strategy Board Game", 640, None, "لعبة من 2 إلى 6 لاعبين.", "A game for 2 to 6 players.", []),
                ("paintset", "ألوان وفرش رسم", "Paint & Brushes Set", 410, None, "ألوان غنية وفرش بمقاسات مختلفة.", "Rich colours with brushes in several sizes.", []),
            ],
            ("دمى وعربيات", "Plush & cars"): [
                ("teddy", "دبدوب بني", "Brown Teddy Bear", 380, 460, "دبدوب ناعم بفيونكة.", "A soft bear with a bow tie.", []),
                ("teddy-2", "دبدوب بيج كبير", "Large Beige Teddy", 560, None, "دبدوب كبير ناعم هدية لأي سن.", "A big soft bear that suits any age.", []),
                ("redcar", "عربية كلاسيك حمرا", "Red Classic Toy Car", 290, None, "مجسّم معدن مكشوف بتفاصيل دقيقة.", "A detailed open-top metal model.", []),
                ("drone", "درون بكاميرا", "Camera Drone", 6900, 7800, "درون سهل التحكم للمبتدئين.", "An easy-to-fly drone for beginners.", []),
                ("drone-2", "درون تصوير أبيض", "White Aerial Drone", 8400, None, "درون بكاميرا مثبّتة للتصوير من فوق.", "A drone with a stabilised camera for aerial shots.", []),
            ],
        },
    },
    {
        "slug": "aleef",
        "name": "أليف",
        "name_en": "Aleef Pets",
        "type": "general",
        "accent": "#0369A1",
        "city": "الإسكندرية",
        "verified": False,
        "tagline": "كل حاجة لصاحبك الأليف",
        "tagline_en": "Everything for your pet",
        "description": "أكل ولعب ومستلزمات للقطط والكلاب.",
        "description_en": "Food, toys and supplies for cats and dogs.",
        "categories": {
            ("كلاب", "Dogs"): [
                ("dogfood", "أكل كلاب جاف", "Dry Dog Food", 560, None, "أكل جاف متوازن للكلاب البالغة.", "Balanced dry food for adult dogs.", []),
                ("dogtreats", "مكافآت كلاب", "Dog Treats", 160, 200, "بسكويت على شكل عظمة للتدريب.", "Bone-shaped biscuits for training.", []),
                ("dogtoy", "عضّاضة عظمة", "Rubber Chew Bone", 130, None, "عضّاضة مطاط تستحمل.", "A tough rubber chew.", []),
                ("doghoodie", "هودي للكلاب", "Dog Hoodie", 340, 410, "هودي قطن يدفّي في الشتا.", "A warm cotton hoodie.", []),
            ],
            ("قطط", "Cats"): [
                ("scratchpost", "عمود خربشة للقطط", "Cat Scratching Post", 720, None, "عمود حبال يحمي أثاث البيت.", "A rope post that saves your furniture.", []),
            ],
        },
    },
    {
        "slug": "khairat",
        "name": "خيرات",
        "name_en": "Khairat Grocery",
        "type": "grocery",
        "accent": "#2F7D32",
        "city": "الفيوم",
        "verified": True,
        "tagline": "من الأرض لبيتك",
        "tagline_en": "From the farm to your home",
        "description": "مؤن ومشروبات وحلويات مختارة من مزارع ومنتجين صغار.",
        "description_en": "Pantry goods, drinks and sweets from small producers.",
        "categories": {
            ("مؤن المطبخ", "Pantry"): [
                ("oliveoil", "زيت زيتون بكر", "Extra Virgin Olive Oil", 390, 450, "عصرة أولى على البارد.", "First cold press.", []),
                ("honey", "عسل نحل طبيعي", "Raw Honey", 240, None, "عسل موالح صافي.", "Clear citrus-blossom honey.", ["honey-2"]),
                ("spices", "تشكيلة بهارات", "Spice Selection", 310, None, "بهارات مطحونة طازة لكل الأكلات.", "Freshly ground spices for every dish.", []),
                ("pasta", "مكرونة إيطالي", "Italian Pasta", 95, None, "مكرونة قمح صلب.", "Durum wheat pasta.", []),
                ("almonds", "لوز محمّص", "Roasted Almonds", 420, 490, "لوز حبة كاملة.", "Whole almonds.", []),
                ("cheese", "جبنة معتّقة", "Aged Cheese", 380, None, "قرص جبنة معتّق بطعم غني.", "A rich, aged cheese wheel.", []),
            ],
            ("مشروبات", "Drinks"): [
                ("coffee", "بن محمّص 250 جم", "Roasted Coffee 250g", 290, 340, "تحميص متوسط بطعم متوازن.", "A balanced medium roast.", ["coffee-2"]),
                ("matcha", "شاي ماتشا", "Matcha Tea", 520, None, "مسحوق ماتشا ناعم للشرب والحلويات.", "Fine matcha for drinks and desserts.", []),
            ],
            ("حلويات وفاكهة", "Sweets & fruit"): [
                ("truffles", "كرات شوكولاتة", "Chocolate Truffles", 260, None, "كرات شوكولاتة بالكاكاو.", "Cocoa-dusted truffles.", []),
                ("chocobox", "علبة شوكولاتة هدايا", "Chocolate Gift Box", 450, 540, "تشكيلة شوكولاتة في علبة هدايا.", "Assorted chocolates in a gift box.", []),
                ("mango", "مانجا بلدي 1 كجم", "Fresh Mangoes 1kg", 85, None, "مانجا طازة من الموسم.", "Fresh seasonal mangoes.", []),
            ],
        },
    },
]  # fmt: skip

REVIEWS = [
    (5, "ممتاز", "المنتج زي الوصف بالظبط والتغليف محترم."),
    (4, "كويس جدًا", "جودة حلوة بالنسبة للسعر."),
    (5, "أنصح بيه", "وصل بسرعة وشكله أحلى من الصورة."),
    (3, "مقبول", "بيأدّي الغرض، بس كنت متوقع أحسن شوية."),
    (4, "راضي", "تجربة شراء سهلة والخامة كويسة."),
]
