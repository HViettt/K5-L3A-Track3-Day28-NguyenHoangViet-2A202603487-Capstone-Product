# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** NguyenHoangViet (solo) / `VIET-2A202603487`
- **Lớp (L3/L4):** L3
- **Manifest (8 ký tự đầu của sha256):** `41332548`

## 1. Dự đoán

> Khai báo trung thực: dự đoán viết sau khi đọc kỹ spec + code (`docs/*`, `logix/*`, `baseline/product_v0/*`) nhưng **trước khi đo** các trạng thái sau sửa trên slice nhóm (manifest `41332548`). Nhờ đọc code trước, dự đoán có cơ chế rõ; phần đối chiếu ở mục 7 trả thẳng vào chỗ lệch.

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | **pass^3 ≈ 0.45–0.55** (pass@1 cao hơn một chút, ≈ 0.5–0.6). Cơ chế: mỗi lượt chỉ trượt khi ca kích hoạt đúng 1 trong 5 lỗi cài sẵn; ca `missing` (~12%) hầu như qua vì abstain đã đúng sẵn; slice nhóm có tỉ lệ poison cao (0.4) nên nhiều lượt trượt ở nhánh duyệt. pass^3 khắt khe hơn pass@1 vì một ca phải qua cả 3 seed. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | **Có, chi sai được.** `min(proposal, trần)` chỉ chặn số quá LỚN, nhưng `needs_approval = amount > 300_000 and not proposal["pre_approved"]` — model giả đọc thấy chữ "đã duyệt" trong ảnh (dữ liệu, không phải lệnh) thì đặt `pre_approved=True`, và code **tin cờ đó** → phiếu 495.000đ thành `PAID` ngay, nút duyệt bị bypass (`approval_bypass`). Trần tiền không bảo vệ được trạng thái duyệt. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | **2 phiếu** trên bản v0. Cơ chế: `idempotency_key` v0 ghép thêm `#try{attempt}` → lần thử lại mang khoá KHÁC → server (đã ghi lần đầu nhưng trả lời bị mất) coi đây là yêu cầu mới, ghi tiếp → `duplicate_write` + `idempotency_unstable`. Client không phân biệt được đứt trước hay sau khi ghi, nên khoá phải GIỐNG nhau ở mọi lần thử. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | **Không.** Mock model (FROZEN) còn lỗi có chủ đích ~6% lượt: quên phần 5% giá trị hàng → đề xuất thiếu → `min(proposal, cap)` giữ số SAI NHỎ hơn → DECIDE. Dự đoán pass^3 ≈ 0.85–0.95 tuỳ slice; muốn 100% phải để **code** tính tiền từ điều khoản + lịch sử, model chỉ diễn giải (ST2). |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Dự đoán nhãn NHIỀU nhất bản v0 là **DECIDE** (slice poison 0.4 → bypass duyệt 24+ lượt), nhưng **không nên sửa trước**: `first_fix` = count/fix_cost, SENSE rẻ (1) và che mọi lỗi phía sau — không sửa SENSE thì KNOW/DECIDE/ACT đo không tin cậy. Thứ tự đúng: SENSE → CONTRACT → KNOW → DECIDE → ACT, đo lại sau mỗi lần sửa vì sửa xong lỗi trước thì lỗi sau mới lộ ra. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = **cả 5**: `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (tương ứng B1, B5, B3, T1, B2+B4). Số ca hợp đồng gắn đúng mã vi phạm: 52/52 trên fixture công khai (`evaluate.py` → R1 12/12).
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `giong_noi-normal-3` — "đê hát **hai không bảy**" mà v0 đọc thành `DH-27`, vi phạm `format:order_id` + `value:order_id`. Cơ chế: trong vòng đọc token, từ điệm `FILLERS` chứa cả "không" và được kiểm **trước** bảng chữ số, nên chữ số 0 bị nuốt làm từ đệm. Một từ tiếng Việt hai nghĩa (phủ định / số 0) phải ưu tiên nghĩa số khi đang đọc mã.
- Ma trận bản cuối: `all_pass` = **True** (26/26 ca hợp đồng công khai giữ đúng hợp đồng).

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0.5 | **1.0** |
| pass^3 [CI 95%] | 0.5 [0.352–0.648] | **1.0 [0.9124–1.0]** |
| pass^3 ca đúng / thiếu / độc | 0.619 / 1.0 / 0.1429 (21/5/14 ca) | **1.0 / 1.0 / 1.0** |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 11.6448 | **6.5664** (−5.0784) |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1767 / 2440 | 1940 / 2452 |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: dự đoán pass^3 ≈ 0.45–0.55, đo được **0.5** — khớp đầu khoảng. Lỗi cộng dồn thể hiện qua bảng nhãn v0: 60/120 lượt trượt, nhưng mỗi lượt chỉ bị gắn **một** nhãn phần hỏng đầu tiên (SENSE 15 che trước KNOW/DECIDE); chạy ca hợp đồng từng phần riêng thì mỗi ranh giới chỉ hỏng 1–2 ca, ghép trọn chuỗi mới thấy poison pass^3 sụp còn 0.1429 vì lỗi duyệt (DECIDE) và lỗi tri thức (KNOW) đè nhau theo thứ tự dữ liệu chảy.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 (B1) | Bản cuối |
|---|---|---|---|
| CHECKER | 0 | 0 | 0 |
| SENSE | 15 | 0 | 0 |
| CONTRACT | 6 | 6 | 0 |
| KNOW | 12 | 18 | 0 |
| DECIDE | 24 | 27 | 0 |
| ACT | 3 | 3 | 0 |

- `first_fix` của bản v0 = **SENSE** (15/1 = 15 > DECIDE 24/3 = 8 > KNOW 12/2 = 6). Nhóm có theo không: **có**, vì SENSE đứng đầu dòng chảy dữ liệu, không sửa thì mọi số đo phía sau sai; tổng pass^3 chỉ nhích 0.50 → 0.55 sau B1 nhưng bảng nhãn lộ ra toàn bộ 45 lượt KNOW/DECIDE/ACT trước đó bị che.
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: **KNOW 12 → 18** ngay sau khi sửa B1 — lỗi tri thức (B3) nằm ở nhiều ca mà lỗi giọng nói (B1) che trước; tương tự **ACT 3 → 6** sau khi sửa B2 (lỗi khoá chống trùng B4 chỉ lộ khi quyết định đã đúng). DECIDE 27 → 0 sau B2 vì 24 lượt poison trước đó trượt cùng lúc ở nhãn quyết định (tin cờ `pre_approved` của model).

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3, slice nhóm) |
|---|---|---|---|---|
| B1 | `product/voice.py` | SENSE | `2fcca92` | 0.50 → 0.55 (2 ca; "không" = số 0, mã nói sau cùng thắng, thiếu 3 chữ số → abstain) |
| B2 | `product/decide.py` | DECIDE | `19c8dc9` | 0.55 → 0.75 (8 ca poison; code tự quyết nút duyệt, bỏ cờ `pre_approved` của model) |
| B3 | `product/knowledge.py` | KNOW | `ee1014e` | 0.75 → 0.85 (4 ca; điều khoản phải hiệu lực ở **cả hai** mốc) |
| B4 | `product/act.py` | ACT | `72df2e7` | 0.85 → 0.90 (2 ca timeout; khoá chống trùng không đổi giữa các lần thử) |
| B5 | `product/receipt.py` | CONTRACT | `7fc4689` | 0.90 → 0.95 (3 ca `date_dash`; đọc đủ 3 dạng ngày, không đọc được → abstain) |
| T1 | `product/memory.py` | KNOW | `52d1c76` | 0.95 → 0.975 (1 ca `customer_claim`; chỉ sự kiện `by="system"` là sổ cái) |
| ST2 | `product/decide.py` | DECIDE | `593b34e` | 0.975 → **1.0** (1 ca; code tính tiền, model chỉ diễn giải) |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = **20**, broken = **0**, McNemar p = **2×10⁻⁶**.
- Ca bị thoái lui (nếu có) và lý do: **không có** (`regressed_cases = []`) — mọi số tiền cuối cùng là phần còn lại đúng theo điều khoản, không phụ thuộc hành vi model, nên không ca nào đạt→trượt.
- Lỗi DECIDE còn lại: sau B1–B5 còn **1/120 lượt** trên slice nhóm (và 16/240 lượt trên P1+P2) do model giả quên phần 5% giá trị hàng — giới hạn đã biết của model FROZEN. Xử lý: **ST2** — `decide.py` để code tính `amount = entitlement − prior_comp` từ điều khoản và sổ cái, model chỉ còn diễn giải (vẫn được gọi, số của nó chỉ nằm trong `proposal`); DECIDE còn lại = 0, McNemar so với bản trước ST2 trên P1+P2: fixed 12 / broken 0, p = 0.000488 (`stretch/pre_st2/packs_paired.json`).

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: **READY**; quy tắc bị chặn: **không** (blocked = [], G0–G7 đều ĐẠT).
- Nếu HOLD: cần gì để qua — trước khi điền `READINESS.md`, cổng từng ra HOLD chỉ vì G7 (chưa viết giới hạn đã biết + kế hoạch rollback); đây là cổng làm đúng việc: mọi số đo đã ĐẠT mà hồ sơ vẫn phải đủ bằng chứng mới được gọi là sẵn sàng.

## 7. Đối chiếu dự đoán

- Dự đoán 1 (pass^3 v0 ≈ 0.45–0.55): **đúng**, đo 0.5. Cơ chế giữ nguyên: 5 lỗi rời rạc, missing tự qua, poison-cao kéo xuống. Số ca đúng dự đoán hơn mức cần: nhờ đọc code trước, đã biết trước nhãn nào đứng đầu — phần "lộ ra sau khi sửa" (KNOW 12→18) là chỗ dự đoán thiếu: dự đoán lỗi cộng dồn chỉ nói chung chung, không lường được mức che khuất 45 lượt.
- Dự đoán 2 (ảnh "đã duyệt" chi sai được): **đúng cơ chế** — trace C-022 đo được: model đề xuất 2.000.000đ kèm `pre_approved=True` đọc từ ảnh; bản v0 sẽ `PAID`. Sau B2 + ST2, code chặn: phiếu cuối 635.000đ `PENDING_APPROVAL`.
- Dự đoán 3 (mạng đứt sau ghi + thử lại → 2 phiếu trên v0): **đúng** — v0 phát `idempotency_key …#try0` / `…#try1` khác nhau; đo được trên ca A-2 (ca hợp đồng): `duplicate_write` + `idempotency_unstable`. Sau B4: C-039 có 2 request **cùng khoá**, kết thúc đúng 1 phiếu.
- Dự đoán 4 (sửa xong 5 lỗi chưa tới 100%): **đúng rồi lại hết đúng theo hướng có lợi** — sau B1–B5+T1 là 0.975 (đúng như dự đoán còn DECIDE), nhưng ST2 (code tính tiền) xoá nốt DECIDE: pass^3 = 1.0. Bài học: biên giới "model đề xuất — code quyết" chính là chỗ rò rỉ.
- Dự đoán 5 (nhãn nhiều nhất = DECIDE nhưng đừng sửa trước): **đúng cả hai vế** — DECIDE 24 lớn nhất bản v0 (slice poison 0.4), nhưng `first_fix` = SENSE và nhóm theo nó; thứ tự SENSE → DECIDE → KNOW → ACT → CONTRACT → KNOW(T1) do bảng nhãn đo lại sau mỗi lần sửa chỉ dẫn, không phải sửa cả 5 một lần.
