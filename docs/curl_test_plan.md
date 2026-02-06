# VideoReport POC — curl Test Plan (Local)

## 0) Set base variables
```bash
export BASE_URL="http://localhost:8005"
export TOKEN="YOUR_BEARER_TOKEN"
```

Optional helpers:
```bash
auth() { echo "Authorization: Bearer $TOKEN"; }
```

---

## 1) Health checks
```bash
curl "$BASE_URL/health"
curl "$BASE_URL/config-check"
```

---

## 2) List videos (should return list)
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos"
```
Note: list responses are lightweight and do not include full transcript or timestamps. Use `/api/videos/{id}` or `/api/videos/{id}/transcript` for full content.

---

## 3) Upload a video
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/video.mp4" \
  -F "transcription_provider=azure" \
  "$BASE_URL/api/videos/upload"
```

Save the returned `id` as `VIDEO_ID`.

---

## 4) Check video status
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID"
```

Wait until `status: completed`.

---

## 5) Get transcript
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID/transcript"
```

If the transcript is only in blob storage:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID/transcript/storage"
```

---

## 6) Summarize
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"video_ids\":[$VIDEO_ID],\"detail\":\"medium\"}" \
  "$BASE_URL/api/summarize"
```

---

## 7) Generate moments + screenshots
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"count":5}' \
  "$BASE_URL/api/videos/$VIDEO_ID/moments"
```

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID/moments/screenshots"
```

---

## 8) Generate transitions + screenshots
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"density":"medium"}' \
  "$BASE_URL/api/videos/$VIDEO_ID/transitions"
```

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID/transitions/screenshots"
```

---

## 9) Build report
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID/report?source=transitions"
```

---

## 10) Save report (example payload)
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "report_markdown":"# Report\n\nExample text",
    "report_html":"<html><body><h1>Report</h1></body></html>",
    "density":"medium",
    "source":"transitions"
  }' \
  "$BASE_URL/api/videos/$VIDEO_ID/report/save"
```

---

## 11) Get saved report metadata
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/videos/$VIDEO_ID/report/saved"
```

---

## 12) Get saved report HTML (may redirect)
```bash
curl -H "Authorization: Bearer $TOKEN" -L \
  "$BASE_URL/api/videos/$VIDEO_ID/report/saved/html"
```

---

## 13) Personas

List:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/personas"
```

Seed:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/personas/seed"
```

Create:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo Persona","prompt_text":"You are a helpful assistant."}' \
  "$BASE_URL/api/personas"
```

Update:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"prompt_text":"Updated persona text"}' \
  "$BASE_URL/api/personas/1"
```

Delete:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -X DELETE "$BASE_URL/api/personas/1"
```

---

## 14) Cleanup (optional)
```bash
curl -H "Authorization: Bearer $TOKEN" \
  -X DELETE "$BASE_URL/api/videos/$VIDEO_ID"
```
