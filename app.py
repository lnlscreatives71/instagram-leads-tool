"""
Shared Success Discovery Station — Flask backend for Vercel
Serves index.html + handles all /api/* routes.
"""

import os
import re
import json
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, send_from_directory
from apify_client import ApifyClient

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Read token from environment variable (set in Vercel dashboard)
ENV_TOKEN = os.environ.get("APIFY_TOKEN", "")


# ─── CORS ─────────────────────────────────────────────────────────────────────

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

@app.route("/api/<path:_>", methods=["OPTIONS"])
@app.route("/", methods=["OPTIONS"])
def options(_=None):
    return jsonify({}), 200


# ─── Static ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/guide")
def guide():
    return send_from_directory(BASE_DIR, "guide.html")


# ─── Helpers ──────────────────────────────────────────────────────────────────

def revenue_projection(followers):
    return round((followers * 0.04 * 3) * 0.015 * 97, 2)


def engagement_rate(avg_likes, avg_comments, followers):
    if not followers:
        return 0.0
    return round(((avg_likes + avg_comments) / followers) * 100, 2)


def parse_posts(posts):
    if not posts:
        return {
            "avgLikes": 0, "avgComments": 0, "totalLikes": 0, "totalComments": 0,
            "postingFrequency": 0, "topPostType": "N/A",
            "reels": 0, "carousels": 0, "images": 0,
        }

    likes    = [p.get("likesCount")    or p.get("likes")    or 0 for p in posts]
    comments = [p.get("commentsCount") or p.get("comments") or 0 for p in posts]

    reels = carousels = images = 0
    for p in posts:
        ptype   = (p.get("type")        or "").lower()
        product = (p.get("productType") or "").lower()
        media   = p.get("images") or []
        if "video" in ptype or "clip" in product or "reel" in product:
            reels += 1
        elif "sidecar" in ptype or (isinstance(media, list) and len(media) > 1):
            carousels += 1
        else:
            images += 1

    dates = []
    for p in posts:
        ts = p.get("timestamp") or p.get("takenAtTimestamp")
        if ts:
            try:
                dt = (
                    datetime.fromtimestamp(int(ts))
                    if isinstance(ts, (int, float))
                    else datetime.fromisoformat(str(ts).replace("Z", "").split("+")[0])
                )
                dates.append(dt)
            except Exception:
                pass

    freq = 0.0
    if dates:
        cutoff = datetime.now() - timedelta(days=30)
        recent = [d for d in dates if d >= cutoff]
        freq = round(len(recent) / 4.33, 1)

    top = max(
        [("Reels", reels), ("Carousels", carousels), ("Images", images)],
        key=lambda x: x[1],
    )[0]

    return {
        "avgLikes":         round(sum(likes)    / len(likes),    0),
        "avgComments":      round(sum(comments) / len(comments), 0),
        "totalLikes":       sum(likes),
        "totalComments":    sum(comments),
        "postingFrequency": freq,
        "topPostType":      top,
        "reels":            reels,
        "carousels":        carousels,
        "images":           images,
    }


def extract_contact(profile):
    email = (
        profile.get("businessEmail") or
        profile.get("publicEmail")   or
        profile.get("email")         or ""
    )
    phone = (
        profile.get("businessPhoneNumber") or
        profile.get("publicPhoneNumber")   or
        profile.get("contactPhoneNumber")  or ""
    )
    bio = profile.get("biography") or profile.get("bio") or ""
    if not email and bio:
        found = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', bio)
        if found:
            email = found[0]
    return {"email": email or "N/A", "phone": phone or "N/A"}


# ─── API Routes ────────────────────────────────────────────────────────────────

@app.route("/api/token_status", methods=["GET"])
def token_status():
    """Tells the frontend whether APIFY_TOKEN is set server-side."""
    return jsonify({"configured": bool(ENV_TOKEN)})


@app.route("/api/discover", methods=["POST"])
def discover():
    try:
        body      = request.get_json(force=True)
        token     = (body.get("token") or "").strip() or ENV_TOKEN
        hashtags  = body.get("hashtags") or []
        limit     = int(body.get("resultsLimit", 150))

        if not token:   return jsonify({"error": "Apify token is required."}), 400
        if not hashtags: return jsonify({"error": "At least one hashtag is required."}), 400

        client = ApifyClient(token)
        run = client.actor("apify/instagram-scraper").start(run_input={
            "hashtags":    hashtags,
            "resultsType": "posts",
            "resultsLimit": limit,
        })
        return jsonify({"runId": run["id"], "status": run["status"]})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/audit", methods=["POST"])
def audit():
    try:
        body      = request.get_json(force=True)
        token     = (body.get("token") or "").strip() or ENV_TOKEN
        usernames = body.get("usernames") or []

        if not token:     return jsonify({"error": "Apify token is required."}), 400
        if not usernames: return jsonify({"error": "No usernames to audit."}), 400

        client = ApifyClient(token)
        run = client.actor("apify/instagram-profile-scraper").start(run_input={
            "usernames":    usernames,
            "resultsLimit": 15,
        })
        return jsonify({"runId": run["id"], "status": run["status"]})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/status", methods=["GET"])
def status():
    try:
        run_id = request.args.get("runId", "")
        token  = (request.args.get("token") or "").strip() or ENV_TOKEN

        if not token or not run_id:
            return jsonify({"error": "runId and token are required."}), 400

        client = ApifyClient(token)
        run = client.run(run_id).get()
        return jsonify({
            "status":           run.get("status"),
            "finishedAt":       run.get("finishedAt"),
            "defaultDatasetId": run.get("defaultDatasetId"),
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/get_profiles", methods=["POST"])
def get_profiles():
    try:
        body      = request.get_json(force=True)
        token     = (body.get("token") or "").strip() or ENV_TOKEN
        run_id    = body.get("runId") or ""
        min_f     = int(body.get("minFollowers", 20000))
        max_f     = int(body.get("maxFollowers", 125000))
        max_audit = int(body.get("maxAudit", 20))

        if not token or not run_id:
            return jsonify({"error": "token and runId are required."}), 400

        client     = ApifyClient(token)
        run        = client.run(run_id).get()
        dataset_id = run.get("defaultDatasetId")

        posts = list(client.dataset(dataset_id).iterate_items(limit=500))

        seen = {}
        for post in posts:
            handle = (
                post.get("ownerUsername") or
                (post.get("owner") or {}).get("username", "")
            )
            if not handle or handle in seen:
                continue
            f_count = (
                post.get("ownerFollowersCount") or
                (post.get("owner") or {}).get("followersCount", 0) or 0
            )
            seen[handle] = {"username": handle, "followers": f_count}

        qualified = {k: v for k, v in seen.items() if min_f <= v["followers"] <= max_f}
        no_data   = {k: v for k, v in seen.items() if v["followers"] == 0}

        audit_list = list(qualified.keys())
        if len(audit_list) < max_audit:
            audit_list += list(no_data.keys())[: max_audit - len(audit_list)]
        audit_list = audit_list[:max_audit]

        return jsonify({
            "usernames": audit_list,
            "stats": {
                "totalPosts":       len(posts),
                "uniqueProfiles":   len(seen),
                "qualifiedProfiles": len(qualified),
                "auditTargets":     len(audit_list),
            },
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/get_results", methods=["POST"])
def get_results():
    try:
        body   = request.get_json(force=True)
        token  = (body.get("token") or "").strip() or ENV_TOKEN
        run_id = body.get("runId") or ""
        min_f  = int(body.get("minFollowers", 20000))
        max_f  = int(body.get("maxFollowers", 125000))

        if not token or not run_id:
            return jsonify({"error": "token and runId are required."}), 400

        client     = ApifyClient(token)
        run        = client.run(run_id).get()
        dataset_id = run.get("defaultDatasetId")

        profiles = list(client.dataset(dataset_id).iterate_items(limit=100))

        leads = []
        for p in profiles:
            handle    = p.get("username") or p.get("handle") or ""
            if not handle:
                continue
            followers = p.get("followersCount") or p.get("followers") or 0
            if followers > 0 and not (min_f <= followers <= max_f):
                continue

            posts = p.get("latestPosts") or p.get("posts") or []
            m = parse_posts(posts)
            c = extract_contact(p)
            eng = engagement_rate(m["avgLikes"], m["avgComments"], followers)
            rev = revenue_projection(followers)

            leads.append({
                "handle":            f"@{handle}",
                "profileUrl":        f"https://instagram.com/{handle}",
                "fullName":          p.get("fullName") or p.get("name") or "",
                "followers":         followers,
                "following":         p.get("followingCount") or 0,
                "totalPosts":        p.get("postsCount") or 0,
                "engagementRate":    eng,
                "postingFrequency":  m["postingFrequency"],
                "avgLikes":          int(m["avgLikes"]),
                "avgComments":       int(m["avgComments"]),
                "totalLikes":        m["totalLikes"],
                "totalComments":     m["totalComments"],
                "topPostType":       m["topPostType"],
                "reels":             m["reels"],
                "carousels":         m["carousels"],
                "images":            m["images"],
                "email":             c["email"],
                "phone":             c["phone"],
                "bio":               (p.get("biography") or "")[:120],
                "revenueProjection": rev,
            })

        leads.sort(key=lambda x: x["engagementRate"], reverse=True)
        return jsonify({"leads": leads})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


# ─── Local dev entry point ─────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, port=5000)
