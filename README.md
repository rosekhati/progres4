# Simple LMS - Django Ninja REST API

README ini berisi ringkasan pengerjaan tugas "Simple LMS - REST API & Authentication System" beserta instruksi lengkap untuk menjalankan, menguji, dan menyiapkan bukti tugas (screenshot / Postman collection).

Project quick facts:
- Django backend dengan Django Ninja (REST API)
- JWT authentication (access + refresh)
- Role-based access control: `admin`, `instructor`, `student`
- Docker Compose untuk environment (Postgres + web)

## Deliverables yang diimplementasikan
- REST API endpoints (auth, courses, enrollments, progress)
- JWT authentication (access + refresh)
- RBAC checks pada endpoint yang membutuhkan izin
- Dokumentasi OpenAPI/Swagger tersedia di `/api/docs`
- `postman_collection.json` untuk testing

---

## Persiapan & Menjalankan (Docker recommended)

1) Jalankan Docker Compose (direkomendasikan):

```bash
cd ~/kuliah/sisi_server/simple-lms
docker compose up -d --build
```

2) Pastikan container berjalan:

```bash
docker compose ps
```

3) Jalankan migrasi database di dalam container web:

```bash
docker compose exec web python3 manage.py migrate
```

4) (Opsional) Seed data sample (jika diperlukan):

```bash
docker compose exec web python3 manage.py seed
```

Catatan: Anda juga bisa menjalankan `manage.py` langsung dari virtualenv host jika tidak menggunakan Docker:

```bash
source venv/bin/activate
./venv/bin/python3 manage.py migrate
```

---

## Akun awal (created otomatis / cara membuat)

- Admin (created otomatis oleh script):
  - username: `admin`
  - password: `admin123`

Jika ingin membuat user manual (non-interaktif) di dalam container:

```bash
docker compose exec web python3 manage.py shell -c "from users.models import User; User.objects.get_or_create(username='instructor1', defaults={'email':'instructor1@example.com','role':'instructor'}); User.objects.get_or_create(username='student1', defaults={'email':'student1@example.com','role':'student'})"
```

Atau daftar lewat API:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"student1","password":"secret123","role":"student","email":"student1@example.com"}'
```

---

## Swagger & Dokumentasi

Buka di browser:

```
http://127.0.0.1:8000/api/docs
```

Ambil screenshot halaman ini sebagai bukti dokumentasi.

---

## Postman

File koleksi Postman ada di repository: `postman_collection.json`.
Import ke Postman, set environment variable `base_url` ke `http://127.0.0.1:8000`.

---

## Daftar Endpoint (ringkasan)

Authentication
- POST `/api/auth/register` — register user
- POST `/api/auth/login` — login dan kembalikan `access`+`refresh`
- POST `/api/auth/refresh` — refresh token
- GET `/api/auth/me` — info user saat ini (protected)
- PUT `/api/auth/me` — update profile (protected)

Courses (public)
- GET `/api/courses` — list courses (filter & pagination)
- GET `/api/courses/{id}` — detail course

Courses (protected)
- POST `/api/courses` — create course (instructor)
- PATCH `/api/courses/{id}` — update course (owner or admin)
- DELETE `/api/courses/{id}` — delete course (admin)

Enrollments
- POST `/api/enrollments` — enroll to course (student)
- GET `/api/enrollments/my-courses` — my enrolled courses (student)
- POST `/api/enrollments/{id}/progress` — mark lesson complete (student)

---

## Langkah Pengujian (curl examples)

1) Login (dapatkan token):

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"student1","password":"secret123"}'
```

Response contoh:

```json
{ "access": "<ACCESS_TOKEN>", "refresh": "<REFRESH_TOKEN>", "token_type": "bearer" }
```

2) Get current user:

```bash
curl http://127.0.0.1:8000/api/auth/me -H "Authorization: Bearer <ACCESS_TOKEN>"
```

3) List courses (public):

```bash
curl http://127.0.0.1:8000/api/courses
```

4) Create course (instructor):

```bash
curl -X POST http://127.0.0.1:8000/api/courses \
  -H "Authorization: Bearer <INSTRUCTOR_ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Django Ninja","description":"Belajar REST API","category_id":null}'
```

5) Enroll course (student):

```bash
curl -X POST http://127.0.0.1:8000/api/enrollments \
  -H "Authorization: Bearer <STUDENT_ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"course_id":1}'
```

6) Mark lesson complete:

```bash
curl -X POST http://127.0.0.1:8000/api/enrollments/1/progress \
  -H "Authorization: Bearer <STUDENT_ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"lesson_id":1}'
```

---

## Informasi RBAC singkat

- `admin`: semua izin, termasuk menghapus course
- `instructor`: boleh membuat dan mengupdate course miliknya
- `student`: boleh enroll dan melacak progress

---

## Checklist Pengumpulan

1. Jalankan semua perintah di bagian "Persiapan & Menjalankan".
2. Ambil screenshot `http://127.0.0.1:8000/api/docs` (Swagger).
3. Import `postman_collection.json` dan jalankan beberapa request (login, list courses, enroll, progress).
4. Commit & push repo ke GitHub/GitLab.
5. Kirim link repo dan screenshot sebagai bukti.

---

Jika kamu mau, saya bisa:
- membuat `REPORT.md` otomatis berisi hasil curl yang bisa kamu jalankan untuk membuat bukti output,
- atau menulis skrip `tests.sh` untuk menjalankan semua curl test secara berurutan (kamu hanya perlu memasukkan token).

Beritahu saya opsi mana yang kamu mau saya tambahkan.

---

## Screenshots

Beberapa screenshot contoh telah disimpan di folder `screnshot/`. Gunakan file-file ini saat mengumpulkan tugas atau tambahkan screenshot tambahan jika perlu.

- **Swagger overview**: [screnshot/swagger-overview.png](screnshot/swagger-overview.png)
- **Auth login response (401/Success example)**: [screnshot/auth-login-response.png](screnshot/auth-login-response.png)
- **Swagger authorize modal (token paste)**: [screnshot/swagger-authorize.png](screnshot/swagger-authorize.png)
- **GET /api/auth/me response**: [screnshot/auth-me.png](screnshot/auth-me.png)

---

## 🧪 How to Run

### 1. Setup Docker
```bash
docker compose up -d --build