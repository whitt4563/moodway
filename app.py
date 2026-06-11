from flask import Flask, request, jsonify, make_response, Response
import requests
import warnings
import json
import os
warnings.filterwarnings("ignore")

app = Flask(__name__)

TOUR_KEY = "7021ace9466e8bdfb6a2145feefe46ede47e4484b910a4f4c11e3c1a4b675466"
GOOGLE_KEY = "AIzaSyBjROrzmgPwiagyIyusyUaJUKvPPbYEHlU"
KAKAO_REST_KEY = "ac7055316a4e97120b115fb2cd5970dc"

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    return response

@app.route("/")
def index():
    with open("index.html", encoding="utf-8") as f:
        content = f.read()
    return Response(content, mimetype="text/html")

@app.route("/api/tour", methods=["GET","OPTIONS"])
def get_tour():
    if request.method == "OPTIONS":
        return Response("", status=204)
    params = {
        "serviceKey": TOUR_KEY,
        "numOfRows": request.args.get("numOfRows","20"),
        "pageNo": 1,
        "MobileOS": "ETC",
        "MobileApp": "MoodWay",
        "_type": "json",
        "arrange": "Q",
        "contentTypeId": request.args.get("contentTypeId","12"),
        "areaCode": request.args.get("areaCode",""),
        "sigunguCode": request.args.get("sigunguCode",""),
    }
    if request.args.get("mapX") and request.args.get("mapY"):
        params["mapX"] = request.args.get("mapX")
        params["mapY"] = request.args.get("mapY")
        params["radius"] = request.args.get("radius","5000")
        params.pop("areaCode", None)
        params.pop("sigunguCode", None)
        res = requests.get("https://apis.data.go.kr/B551011/KorService2/locationBasedList2", params=params, verify=False)
    else:
        res = requests.get("https://apis.data.go.kr/B551011/KorService2/areaBasedList2", params=params, verify=False)
    data = res.json()
    items = data.get("response",{}).get("body",{}).get("items",{}).get("item",[])
    if not isinstance(items, list):
        items = [items] if items else []
    return jsonify({"items": items})

@app.route("/api/search", methods=["GET","OPTIONS"])
def search_place():
    if request.method == "OPTIONS":
        return Response("", status=204)
    keyword = request.args.get("keyword", "")
    lat = request.args.get("lat", "")
    lng = request.args.get("lng", "")
    category = request.args.get("category", "")
    params = {"query": keyword, "size": 10}
    if lat and lng:
        params["x"] = lng
        params["y"] = lat
        params["sort"] = "distance"
    if category:
        params["category_group_code"] = category
    res = requests.get("https://dapi.kakao.com/v2/local/search/keyword.json",
        headers={"Authorization": f"KakaoAK {KAKAO_REST_KEY}"},
        params=params)
    return make_response(res.content, res.status_code, {"Content-Type": "application/json"})

@app.route("/api/detail", methods=["GET","OPTIONS"])
def get_detail():
    if request.method == "OPTIONS":
        return Response("", status=204)
    params = {
        "serviceKey": TOUR_KEY,
        "MobileOS": "ETC",
        "MobileApp": "MoodWay",
        "_type": "json",
        "contentId": request.args.get("contentId",""),
    }
    res = requests.get("https://apis.data.go.kr/B551011/KorService2/detailCommon2", params=params, verify=False)
    return make_response(res.content, res.status_code, {"Content-Type": "application/json"})

@app.route("/api/gemini", methods=["GET","POST","OPTIONS"])
def get_gemini():
    if request.method == "OPTIONS":
        return Response("", status=204)
    if request.method == "GET":
        prompt = request.args.get("prompt","")
    else:
        try:
            body = request.get_json(force=True, silent=True)
            prompt = body.get("prompt","") if body else ""
        except:
            prompt = ""
    if not prompt:
        return jsonify({"error": "prompt 없음"}), 400
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GOOGLE_KEY}"
    res = requests.post(url, json={"contents":[{"parts":[{"text":prompt}]}]})
    data = res.json()
    if "candidates" not in data:
        return jsonify({"error": str(data)}), 500
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return make_response(jsonify({"text": text}))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
