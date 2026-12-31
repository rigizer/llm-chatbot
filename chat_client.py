"""Standard-library client for the Docker API, including Python 3.16."""
import argparse
import json
import urllib.request


def chat(url, question):
    payload = {
        "config": {
            "lore": True, "my_name": "민준", "partner_name": "서연",
            "my_gender": "남성", "partner_gender": "여성",
            "my_personality": "다정함", "partner_personality": "솔직함",
            "relationship_desc": "사진 동아리 친구",
        },
        "user_input": question,
    }
    request = urllib.request.Request(
        url.rstrip("/") + "/chat", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    result = chat(args.url, args.question)
    print(result["reply"])
    for source in result["sources"]:
        print("·", source["title"])
