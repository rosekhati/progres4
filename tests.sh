#!/usr/bin/env bash
set -euo pipefail

# Simple test runner for Simple LMS API
# Requires: curl, jq

BASE_URL=${BASE_URL:-http://127.0.0.1:8000}
OUT=REPORT.md
echo "API Test Report" > "$OUT"
echo "Base URL: $BASE_URL" >> "$OUT"
echo "" >> "$OUT"

echo "1. Login admin (if exists)" | tee -a "$OUT"
ADMIN_TOKEN=$(curl -s -X POST "$BASE_URL/api/auth/login" -H "Content-Type: application/json" -d '{"username":"admin","password":"admin123"}' | jq -r '.access // empty') || true
echo "ADMIN_TOKEN=$ADMIN_TOKEN" >> "$OUT"

echo "2. Login instructor1" | tee -a "$OUT"
INST_TOKEN=$(curl -s -X POST "$BASE_URL/api/auth/login" -H "Content-Type: application/json" -d '{"username":"instructor1","password":"123"}' | jq -r '.access // empty') || true
echo "INSTRUCTOR_TOKEN=$INST_TOKEN" >> "$OUT"

echo "3. Login student1" | tee -a "$OUT"
STU_TOKEN=$(curl -s -X POST "$BASE_URL/api/auth/login" -H "Content-Type: application/json" -d '{"username":"student1","password":"123"}' | jq -r '.access // empty') || true
echo "STUDENT_TOKEN=$STU_TOKEN" >> "$OUT"

echo "" >> "$OUT"
echo "4. List courses (public)" | tee -a "$OUT"
curl -s "$BASE_URL/api/courses" | jq '.' >> "$OUT" || true

echo "" >> "$OUT"
echo "5. Course detail (id=1)" | tee -a "$OUT"
curl -s "$BASE_URL/api/courses/1" | jq '.' >> "$OUT" || true

echo "" >> "$OUT"
echo "6. Create course (instructor)" | tee -a "$OUT"
if [ -n "$INST_TOKEN" ]; then
  curl -s -X POST "$BASE_URL/api/courses" \
    -H "Authorization: Bearer $INST_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"title":"Auto Course","description":"Created by test script","category_id":null}' | jq '.' >> "$OUT" || true
else
  echo "SKIPPED (no instructor token)" >> "$OUT"
fi

echo "" >> "$OUT"
echo "7. Enroll student to course 1" | tee -a "$OUT"
if [ -n "$STU_TOKEN" ]; then
  curl -s -X POST "$BASE_URL/api/enrollments" \
    -H "Authorization: Bearer $STU_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"course_id":1}' | jq '.' >> "$OUT" || true
else
  echo "SKIPPED (no student token)" >> "$OUT"
fi

echo "" >> "$OUT"
echo "8. My enrolled courses (student)" | tee -a "$OUT"
if [ -n "$STU_TOKEN" ]; then
  curl -s "$BASE_URL/api/enrollments/my-courses" -H "Authorization: Bearer $STU_TOKEN" | jq '.' >> "$OUT" || true
else
  echo "SKIPPED (no student token)" >> "$OUT"
fi

echo "" >> "$OUT"
echo "9. Mark progress (lesson_id=1, course_id=1)" | tee -a "$OUT"
if [ -n "$STU_TOKEN" ]; then
  curl -s -X POST "$BASE_URL/api/enrollments/1/progress" \
    -H "Authorization: Bearer $STU_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"lesson_id":1}' | jq '.' >> "$OUT" || true
else
  echo "SKIPPED (no student token)" >> "$OUT"
fi

echo "" >> "$OUT"
echo "Tests complete. Report saved to $OUT"
echo "Note: this script requires 'jq' to pretty-print JSON. Install jq if missing." >> "$OUT"
chmod +x tests.sh
