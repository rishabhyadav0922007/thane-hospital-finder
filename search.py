import pandas as pd 
import numpy as np 


final=pd.read_csv("thane_hospitals_final.csv")
dm=pd.read_csv("disease_mapping.csv")

EQUIP = {"ICU": "ICU", "Cath lab": "Cath_Lab", "CT scan": "CT_Scan",
         "MRI": "MRI", "Dialysis": "Dialysis", "NICU": "NICU", "Blood bank": "Blood_Bank"}


# distance cal from the user 
# lat1--> user lat , log2--->user ka log
# lat2-->hospital ka lat ,  log2--->hostipat ka log 


def distance_km(lat1,log1,lat2,log2):
    lat1,log1,lat2,log2=map(np.radians,[lat1,log1,lat2,log2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((log2 - log1) / 2) ** 2

    return 6371 * 2 * np.arcsin(np.sqrt(a))


# hospital find karna acc to disease
# my_lat,my_log user ka hai 


def search(disease,my_lat,my_log):
    row=dm[dm["disease"].str.lower()==disease.lower()]
    
    if row.empty:
        return "disease not found "
    row=row.iloc[0]
    need=[EQUIP[e] for e in row["required_equipment"].split(";") if e in EQUIP]
    df=final[final["coord_quality"]=="exact"].copy()
    df["distance_km"]=distance_km(my_lat,my_log,df["lat"],df["log"]).round(1)
    df=df.sort_values("distance_km")

# Equipment availability check karna

    all_yes=(df[need]=="Yes").all(axis=1)
    any_no=(df[need]=="No").any(axis=1)
    cols = ["Hospital_Name", "distance_km"] + need


    return {
    "specialty": row["required_specialty"],
    "emergency": row["emergency"],
    "confirmed": df[all_yes][cols].head(5).to_dict("records"),
    "call_to_confirm": df[~all_yes & ~any_no][cols].head(5).to_dict("records"),
    }

if __name__ == "__main__":
    print(search("Heart attack", 19.2, 72.97))