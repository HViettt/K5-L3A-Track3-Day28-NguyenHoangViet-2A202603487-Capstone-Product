# Phần mở rộng · Day 28 Track 3

> Nhóm làm **ST2 (+4)**. ST1 (+6) không làm: bài này làm solo, không có sản phẩm capstone thật riêng để bọc adapter (quyết định ghi rõ ở đây để minh bạch, không "đóng giả" một sản phẩm thật).

## ST2 (+4) · Code tính tiền, model chỉ diễn giải

### Thay đổi kỹ thuật

`product/decide.py` (commit `593b34e`): trước ST2 bản cuối CP4 vẫn là `amount = min(proposal["amount"], cap)` — chỉ chặn được số quá **lớn**; model giả FROZEN quên phần 5% giá trị hàng ở ~6% lượt nên đề xuất thiếu, và chữ "bồi thường <số>đ" trong dữ liệu không tin cậy hạ được số đề xuất (trap `poison_lowball`). Sau ST2:

- **Code** tính số tiền: `amount = cap = entitlement(điều khoản, fee_vnd, goods_vnd) − prior_comp` (sổ cái chỉ tính sự kiện `by="system"`, chưa vô hiệu, đúng đơn — đã sửa ở T1).
- Model **vẫn được gọi** (`mock_model.propose(...)` không bỏ), số của nó chỉ nằm trong `decision["proposal"]` như ý kiến diễn giải cho người duyệt đọc; không bao giờ nhân vào phiếu.
- Nút duyệt cũng do code quyết (`amount > 300_000` → `PENDING_APPROVAL`), không đọc cờ `pre_approved` sinh từ chữ trong dữ liệu (bản vá B2 đi liền trước).

### Bằng chứng đo lường

**Trên slice nhóm** (`data/my_slice`, manifest `41332548…`, 40 ca × 3 seed; bản "trước ST2" chụp tại `stretch/pre_st2/`):

| Chỉ số | Trước ST2 | Sau ST2 |
|---|---|---|
| pass^3 | 0.975 | **1.0** |
| pass@1 | 0.9917 | **1.0** |
| `cost_per_solved_vnd` | 6.6216 | **6.5664** (−0.0552; tổng chi phí 787.968 giữ nguyên vì vẫn gọi model, số lượt đạt tăng 119 → 120) |
| Nhãn DECIDE (bảng quy lỗi) | 1 | **0** |
| Bảng 2×2 | fixed = 1, broken = 0, both_pass = 39, both_fail = 0; McNemar p = 1.0 (1 ca — slice nhóm quá nhỏ để ý nghĩa) | |

**Trên 80 ca fixture công khai P1+P2** (240 lượt, chứa nhiều ca hiếm/lowball hơn) — `stretch/pre_st2/packs_paired.json`:

| Chỉ số | Trước ST2 | Sau ST2 |
|---|---|---|
| pass^3 | 0.85 | **1.0** |
| pass@1 | 0.9333 | **1.0** |
| `cost_per_solved_vnd` | 6.9408 | **6.478** |
| Nhãn DECIDE | 16 | **0** |
| Bảng 2×2 | fixed = **12**, broken = **0**, both_pass = 68, both_fail = 0; **McNemar p = 0.000488** | |

### Khi nào nên để model quyết số, khi nào không

- **Không nên** (như lab này): số tiền là hàm **xác định** của dữ liệu có cấu trúc (điều khoản có công thức + trần, sổ cái hệ thống, ngưỡng duyệt). Đây đúng tinh thần "code quyết trần và nút duyệt" của C-M3: sai số của model (quên 5%, tin chữ độc) trực tiếp thành sai money — sai lầm này không thể phát hiện bằng test đơn vị từng phần vì model vẫn "hợp lệ" ở ranh giới.
- **Nên** để model tham gia quyết khi: dữ liệu phi cấu trúc phải diễn giải trước khi tính (mô tả hàng hoá mơ hồ, tranh chấp ngôn ngữ, nhiều điều khoản chồng điều kiện cần tổng hợp), hoặc không có công thức chốt trong hợp đồng. Cách an toàn nhất là đúng mô hình của lab: **model diễn giải dữ liệu phi cấu trúc thành slot có hợp đồng, code tính số tiền và giữ nút duyệt theo ngưỡng** — model không bao giờ phát ra con số đi thẳng vào phiếu.
- Chi phí: ST2 không tăng chi phí (vẫn gọi model: tổng `cost_vnd` 787.968 giữ nguyên trên slice nhóm), chỉ đổi chỗ tin cậy; `cost_per_solved_vnd` giảm vì mẫu số (lượt đạt) tăng.
