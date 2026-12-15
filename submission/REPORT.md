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

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = _(điền)_
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: _(điền)_
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | _(điền)_ | _(điền)_ |
| pass^3 [CI 95%] | _(điền)_ | _(điền)_ |
| pass^3 ca đúng / thiếu / độc | _(điền)_ | _(điền)_ |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | _(điền)_ | _(điền)_ |
| Độ trễ p50 / p95 (ms, mô phỏng) | _(điền)_ | _(điền)_ |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: _(điền)_

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | _(điền)_ | _(điền)_ | _(điền)_ |
| CONTRACT | _(điền)_ | _(điền)_ | _(điền)_ |
| KNOW | _(điền)_ | _(điền)_ | _(điền)_ |
| DECIDE | _(điền)_ | _(điền)_ | _(điền)_ |
| ACT | _(điền)_ | _(điền)_ | _(điền)_ |

- `first_fix` của bản v0 = _(điền)_. Nhóm có theo không, vì sao: _(điền)_
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: _(điền)_

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B? | _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = _(điền)_, broken = _(điền)_, McNemar p = _(điền)_
- Ca bị thoái lui (nếu có) và lý do: _(điền)_
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: _(điền)_

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
