# 3. Permissions: roles, sign-in types, 2FA

## Five roles

| Role | Who | What they can do (short) |
|---|---|---|
| `superadmin` | technical lead | everything: users, settings, statistics, sign-in history, activity log, private appeal files |
| `editor` | content editor | posts (news/announcement/event), media |
| `faculty` | faculty admin | **only their own faculty** (`scope`) and its departments; posts (edits only their own) |
| `pages` | pages editor | static pages, documents, videos, quick services, posts (only their own) |
| `sdg` | SDG manager | SDG only (17 goals): text, images, PDF reports |

**The full table (every collection × every role: read/create/update/delete)** is generated from the code: [reference → Rol × kolleksiya](../reference.md). Its source is `backend/apps/panel/collections.py` (`access` and `rules`) and `globals_.py`.

User status (`status`): `active`, `invited`, `disabled`. **When `disabled`, the user’s tokens stop working immediately** — when a staff member leaves, the quickest way is Users → set the status to “Closed”.

## Roles in the staff cabinet (role-based panel)

> **Who does what in the cabinet:** roles are assigned **by the superadmin only** — on the Users page: account, role and **HEMIS ID** (in the new-account form or with the “HEMIS” button on a row). A HEMIS position (dean, head of department, teacher) gives **no role at all** on the site — automatic role assignment by position (`Role.hemis_role`, `User.hemis_auto`) was removed in `accounts.0011`; accounts created automatically before became ordinary accounts. **Any staff member can sign in** through HEMIS, but **a staff member without a role sees only the Dashboard and the extra KPI section** (kpi.uzswlu.uz) — profile, photo, documents and news return `403` (`code: no_role`). A role holder gets full access to the role’s sections. `GET /api/me` returns `hasRole`. Code: `apps/hemis/access.py` (`account`, `cabinet_allowed`), `apps/api/staff_auth.py` (`IsStaff` — viewing, `HasCabinetRole` — actions).

**Separate** from the admin panel roles: in the site cabinet (`/dashboard`) each staff member’s role is detected **automatically from the HEMIS position**, and a matching panel is shown (`role` and `panel` in the `GET /api/me` response). Code: `backend/apps/api/cabinet_roles.py`.

| Role | How it is detected | What the panel shows |
|---|---|---|
| `dean` | position “Dean” (not a deputy) | faculty figures (students, teachers, departments, programmes), departments and their staff counts, a link to the faculty page |
| `chair_head` | position “Head of department” | department staff (with links to their pages) |
| `teacher` | HEMIS staff type “12” (teaching staff) | a link to the personal page (documents, research links — in the cabinet itself) |
| `staff` | all other staff | a link to the personal page |
| `student` | when HEMIS **student** sign-in is connected | “coming soon” for now (student OAuth is not connected yet) |

With several positions, the highest wins: `dean` > `chair_head` > `teacher` > `staff`. The role is **for display only** — cabinet permissions do not change: every staff member sees and changes only their own HEMIS ID (`/api/me*`, no IDOR). Tests: `tests/api/test_cabinet_roles.py`.

**Permissions — actions and the library.** A role gets **actions** per section: `read`, `create`, `update`, `delete` — for example, it may add and edit news but not delete it. Any write action also grants viewing. The server checks the exact action on every request (`roles.allows`), and the buttons in the admin panel and cabinet follow it. **Permission sets** (admin → “Rollar va ruxsatlar” → the “Ruxsat töplamlari” tab, `/rollar?tab=toplamlar`; the old `/ruxsatlar` redirects there; superadmin only): reusable permission sets (`PermissionSet`, `/api/cms/permission-sets`); a role can have several sets attached — the role’s final permissions = its own ticks + the sum of the sets (`Role.effective`). When a set changes, the roles linked to it change at once; when it is deleted, it is removed from the roles. `accounts.0012`: the old `'write'` → `[read, create, update, delete]` (nobody’s abilities changed). The old notation (`'read'`/`'write'`) is still accepted by the API.

**When a new model is added.** The list of sections lives only in the backend: `apps/accounts/roles.py` → `SECTIONS` (name, group) and `SECTION_PATHS` (admin page). The admin panel takes it from `sections` in the `/api/cms/users/me` response — the permission tables update themselves. For a new collection or global there are two ways: (1) if it will be given to roles, add a key to `SECTIONS` and `SECTION_PATHS` and write `section = '<key>'` in the collection; (2) if only the superadmin writes to it, add its slug to `roles.SUPER_ONLY`. If you do neither, `tests/panel/test_sections_registry.py` fails, so a section never silently disappears.

**The role list.** **superadmin** is the only system role (everything; its permissions are fixed and it cannot be deleted — otherwise nobody might be able to sign in). Every other role — Content editor, Pages editor, SDG manager too — is an ordinary role: its sections live in the database, and the superadmin **can change or remove any of its permissions or delete the role entirely** (a role that has users cannot be deleted). The Faculty admin, Dean, Rector, Head of department and Teacher roles were removed by migrations `accounts.0009`/`0010` (those with users stay as ordinary roles). Create a new role with the “New role” button; every role card has an **edit icon** (the Roles page is superadmin-only). A role has the tick “May also edit other people’s news, announcements and events” (by default only on Content editor); without it the role changes only what it wrote. The Role × collection table (`reference.md`) is the starting state of the built-in roles; the real permissions are always the role’s current sections. A role with users can be deleted too: those users keep their accounts but are left without permissions, and the superadmin gives them a suitable new role.

**HEMIS position → admin role** (removed 2026-11-24 — now only the superadmin assigns roles; the text below is kept for history): when a staff member in such a position signed in to the admin panel through HEMIS, an account was **created automatically** without a password, and the role and faculty scope (`User.scope`) were taken from HEMIS and refreshed on every sign-in. Rules: one HEMIS position maps to only one role; it is never mapped to the system role (superadmin); if the scope is not found in HEMIS, a scoped role can change nothing; when a mapping is removed, the automatic accounts are closed (they are not re-enabled by themselves — the superadmin does that); manually created accounts (with a HEMIS ID attached) keep their role, only the profile is refreshed. The “Open admin panel” button in the cabinet (`GET /api/me/admin-link`) gives a **one-time** 60-second link (`/api/auth/hemis/handoff`). The site’s top profile menu (for a signed-in staff member) shows a **“My sections”** block: the role name and the sections the role allows (with an edit/view mark); clicking a section opens exactly that admin page (redirects only to known pages from `SECTION_PATHS`, never to another address). Tests: `tests/hemis/test_admin_access.py`.

**Entering data from the cabinet (on the site itself).** A staff member with a role sees a “News menu” section in the cabinet (if they have **write** permission for news, announcements or events): from here they write, edit, delete and upload a cover image. Clicking the section in the profile menu opens it too. The permissions are **the same** as in the admin panel (`/api/me/cms/*` reuses the panel code, `apps/panel/cabinet.py`): section × read/write, faculty scope, “edits only their own posts”. The list has a title search (in 4 languages) and a month filter: the site proxy turns `q`/`month` into a backend filter and passes no other `where`. For now only `posts` and `media` uploads for the cover; other sections (media, faculty, department, staff) are in the admin panel — the profile menu shows them with a mark saying they lead to the admin panel. Tests: `tests/panel/test_cabinet_cms.py`.

**Cabinet tasks** were removed (2026-11-24): they relied on the HEMIS position (dean → heads of department), while the cabinet is now open only by the admin panel role. The `StaffTask` table is kept for old records.

## Object-level rules (beyond the role table)

- A **faculty admin** (`faculty`) changes only the faculty in `User.scope` and its departments; anything else is `403`; a department cannot be moved to another faculty. **A faculty admin with an empty `scope` can change nothing** (safe default) — remember to fill in `scope` when you create a new `faculty` user.
- **Posts**: `faculty` and `pages` edit/delete/restore only their own; `editor` and `superadmin` — all of them.
- **Users**: everyone except `superadmin` sees and changes only themselves; nobody can raise their own role.
- **The last active superadmin** cannot have their role changed, account closed or deleted (`400`: “the only active superadmin”) — so the panel is never left without an owner. When there is only one active superadmin, the main dashboard shows a warning: give the superadmin role to a second trusted person. Code: `collections.py: Users.is_last_superadmin`.


## Sign-in types (who signs in how)

| Type | For whom | How | Lifetime | Code |
|---|---|---|---|---|
| Session cookie | admin panel (browser) | `POST /api/cms/users/login` | 12 hours | `apps/panel/auth.py` |
| JWT (`Authorization: Bearer …`) | Swagger, Postman, scripts | the `token` from the same login response | `JWT_TTL_SECONDS` (8 hours) | `apps/panel/jwt.py` |
| `API_TOKEN` | **the site server** (Nuxt) → public API | `Authorization: Bearer <API_TOKEN>` | permanent (rotated) | `apps/api/common.py` |
| Staff session | staff cabinet (`/api/me*`) | through HEMIS (my.gov) OAuth | 12 hours | `apps/api/staff_auth.py`, `apps/hemis/views.py` |

Important details:

- Writing requests with a cookie (`POST/PATCH/DELETE`) are checked by `Origin`: the admin panel address must be in `TRUSTED_ORIGINS`. With JWT this is not required.
- **A JWT is revoked** on `logout`, `refresh-token`, password change, account closure (`RevokedToken`).
- **Sign-in lockout**: 5 wrong passwords → 15 minutes (the same for non-existent logins — logins cannot be guessed). The superadmin unblocks on the Users page (“Unblock”).
- Rotating `API_TOKEN` without downtime: `API_TOKEN=new,old` → update the frontend → `API_TOKEN=new`.
- Create a staff cabinet token for testing: `python manage.py issue_staff_session <hemis_id>`.

## 2FA (two-step verification)

- A user turns it on in **Profile → “Two-step verification”** (Google/Microsoft Authenticator, 1Password …). 8 one-time backup codes are issued.
- When on, sign-in has two steps: `POST /users/login` → `twoFactorRequired` + `challenge`; `POST /users/login/2fa` completes it. Code errors also lock after 5; one code never works twice.
- **Make it mandatory**: `backend/.env` → `REQUIRE_2FA_ROLES=superadmin,editor`. These roles get no panel data until they turn 2FA on.
- **Lost phone**: sign in with a backup code, or the superadmin resets the user’s 2FA on the Users page (`POST /users/2fa/reset`).
- Signing in through HEMIS does not ask for TOTP (HEMIS’s own authentication is relied on). Code: `apps/panel/twofactor.py`.

## How to check permissions

| Question | Answer |
|---|---|
| “Can the `editor` role do X?” | the [reference](../reference.md) table; or Swagger → role filter (`?role=editor`) ([05-swagger](05-swagger.md)) |
| Automatic check | `python manage.py test tests.security.test_role_matrix` — every role × every action is compared with the Swagger description and the real response |
| IDOR, faculty scope, post owner | `tests/security/test_access_control.py` |
| JWT and roles | `tests/security/test_jwt_roles.py`, `tests/security/test_auth.py` |

## Want to change a permission

1. In `backend/apps/panel/collections.py`, change the collection’s `access` dictionary (for an object rule — `can()`/`scope()` and the `rules` text).
2. Show/hide a page in the admin panel: `admin/src/router.ts` → `meta.roles` (this is only a convenience; **the real protection is the backend**).
3. `cd backend && python manage.py test tests.security` and `python manage.py build_docs` (the table is updated).

Detailed recipe: [12-qanday-qilaman](12-qanday-qilaman.md).
