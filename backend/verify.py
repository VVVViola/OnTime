"""Compare saved Colab predictions with the local model and HTTP endpoint."""
import csv, io, json, sys
from pathlib import Path
from zipfile import ZipFile
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import numpy as np
from main import ROOT, model, features, Order

downloads = Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/"Downloads"
def records(archive, member):
    with ZipFile(downloads/archive) as z:
        return list(csv.DictReader(io.StringIO(z.read(member).decode("utf-8-sig"))))

orders = records("Food_Delivery_Backup.zip","Food_Delivery_Backup/Datasets/Test_Data.csv")
reference = {r["Order_ID"]:float(r["Predicted_Time_Min"]) for r in records("Final_Evaluation.zip","Prediction_Results.csv")}
assert len(orders)==len(reference)==9899
assert {r["Order_ID"] for r in orders}==set(reference)
inputs = [Order.model_validate({f:r[f] for f in features}, strict=False).model_dump() for r in orders]
pred = model.predict([[row[f] for f in features] for row in inputs])
expected = np.array([reference[r["Order_ID"]] for r in orders])
print("Rows:",len(pred),"max difference:",abs(pred-expected).max(),flush=True)
np.testing.assert_allclose(pred, expected, rtol=0, atol=1e-7)
url = "http://127.0.0.1:8000"
def request(path, data=None):
    body = None if data is None else json.dumps(data).encode()
    with urlopen(Request(url+path, data=body, headers={"Content-Type":"application/json"}),timeout=10) as response:
        return json.load(response)

print(request("/health"))
assert request("/model-info")["selected_features"]==features
assert "/predict" in request("/openapi.json")["paths"]
for i in (0,1,2,int(np.argmax(pred)),len(orders)-1):
    result = request("/predict",inputs[i])
    assert abs(result["predicted_total_minutes"]-expected[i])<=0.000051
    assert result["outside_observed_range"]==bool(not 10<=expected[i]<=180)
    print(orders[i]["Order_ID"],result)
    if i==0:
        (ROOT/"sample_response.json").write_text(json.dumps(result,indent=2))
for key,value in [("Order_Hour",25),("Weather","typo"),("Time_taken_min",51)]:
    try:
        request("/predict",{**inputs[0],key:value})
    except HTTPError as e:
        assert e.code==422
    else:
        raise AssertionError(key)
print("All checks passed.")
