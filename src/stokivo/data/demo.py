import pandas as pd

def products() -> pd.DataFrame:
    return pd.DataFrame([
        {"sku":"GR-001","name":"Basmati rice · 5 kg","category":"Grocery","stock":42,"reorder":20,"cost":1180.0,"price":1450.0},
        {"sku":"GR-002","name":"Cooking oil · 1 L","category":"Grocery","stock":12,"reorder":15,"cost":480.0,"price":560.0},
        {"sku":"EL-014","name":"LED bulb · 12 W","category":"Electrical","stock":8,"reorder":10,"cost":210.0,"price":290.0},
        {"sku":"HC-008","name":"Hand wash · 250 ml","category":"Household","stock":31,"reorder":12,"cost":145.0,"price":195.0},
        {"sku":"GR-009","name":"Tea · 450 g","category":"Grocery","stock":6,"reorder":10,"cost":690.0,"price":820.0},
        {"sku":"ST-021","name":"Notebook · A4","category":"Stationery","stock":54,"reorder":15,"cost":95.0,"price":140.0},
    ])

def weekly_sales() -> pd.DataFrame:
    return pd.DataFrame([
        {"day":"Mon","revenue":18200},{"day":"Tue","revenue":22400},{"day":"Wed","revenue":19600},
        {"day":"Thu","revenue":27100},{"day":"Fri","revenue":24800},{"day":"Sat","revenue":31900},{"day":"Sun","revenue":28600},
    ])

def recent_sales() -> pd.DataFrame:
    return pd.DataFrame([
        {"receipt":"ST-1048","time":"Today, 04:42 PM","customer":"Walk-in customer","items":4,"total":3250,"status":"Paid"},
        {"receipt":"ST-1047","time":"Today, 04:18 PM","customer":"Ayesha Khan","items":2,"total":1840,"status":"Paid"},
        {"receipt":"ST-1046","time":"Today, 03:56 PM","customer":"Walk-in customer","items":7,"total":4920,"status":"Paid"},
    ])
