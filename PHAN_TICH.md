# Phân tích lỗi: bộ nhớ đệm báo giá

## 1. Chạy tay kịch bản (mã hiện tại)

| Lần hỏi | Khóa | Gọi dịch vụ? | _cache sau lần hỏi |
|---|---|---|---|
| 1. `quote(5.2, "Bike")` | `5` (`int(5.2)`) | Có (`calls = 1`, trả `35400`) | `{5: 35400}` |
| 2. `quote(5.2, "Car")` | `5` (`int(5.2)`) | Không (`calls = 1`, trả nhầm `35400`) | `{5: 35400}` |
| 3. `quote(5.8, "Bike")` | `5` (`int(5.8)`) | Không (`calls = 1`, trả nhầm `35400`) | `{5: 35400}` |
| 4. `quote(5.24, "Bike")` | `5` (`int(5.24)`) | Không (`calls = 1`, trả `35400` nhưng trúng khóa `5` sai đặc tả) | `{5: 35400}` |

## 2. Khóa thiếu loại xe; vì sao không dùng list

- **Nguyên nhân Car 5,2 km trả giá của Bike:** Mã cũ đặt `key = int(distance_km)`, chỉ lưu phần nguyên của quãng đường mà **thiếu thông tin loại xe (`vehicle`)**. Ở lần hỏi đầu tiên, `Bike 5,2 km` tạo khóa `5` với giá `35400`. Ở lần hỏi thứ hai, `Car 5,2 km` cũng cho khóa `5` nên bộ nhớ đệm coi là đã có sẵn và trả luôn giá `35400` của Bike mà không gọi dịch vụ.
- **Vì sao không dùng `list` `[quãng đường, loại xe]` làm khóa:** Khóa của `dict` (bảng băm) bắt buộc phải băm được (`hashable`), tức là giá trị không đổi sau khi tạo để vị trí trong bảng băm luôn cố định. `list` là kiểu dữ liệu có thể thay đổi (`mutable`), nên Python không cho phép băm và sẽ báo lỗi `TypeError: unhashable type: 'list'`. Phải dùng `tuple` `(round(distance_km, 1), vehicle)` vì `tuple` (chứa số thực và chuỗi) bất biến và băm được.

## 3. int hay round

| Quãng đường (`distance_km`) | `int(distance_km)` | `round(distance_km, 1)` (Python 3) |
|---|---|---|
| `5.2` | `5` | `5.2` |
| `5.24` | `5` | `5.2` |
| `5.8` | `5` | `5.8` |
| `5.25` | `5` | `5.2` |

- **Khác biệt:** `int(distance_km)` cắt bỏ hoàn toàn phần thập phân, nên mọi quãng đường từ `5.0` đến `5.999...` đều bị gộp chung. `round(distance_km, 1)` giữ lại độ chính xác tới `0,1 km`. Riêng `5.25` biểu diễn chính xác trong nhị phân (`21/4`), và hàm `round()` của Python 3 áp dụng quy tắc làm tròn đến số chẵn gần nhất (*round half to even*), nên `round(5.25, 1)` cho `5.2` (nếu nghiệp vụ yêu cầu làm tròn nửa lên thành `5.3` thì cần dùng `decimal.Decimal` với `ROUND_HALF_UP`).
- **Các khóa trùng nhau:**
  - Với `int(distance_km)`: cả bốn quãng đường `5.2`, `5.24`, `5.8`, `5.25` đều trùng vào cùng khóa `5`.
  - Với `round(distance_km, 1)`: `5.2`, `5.24` và `5.25` trùng nhau ở khóa `5.2`; còn `5.8` tách thành khóa riêng `5.8`.

## 4. Gọi dịch vụ với quãng đường nào

- Nếu gọi `self._service.price(distance_km, vehicle)` bằng **quãng đường gốc**, giá được lưu vào bộ nhớ đệm sẽ **phụ thuộc vào thứ tự khách hỏi giá đầu tiên** (ai gây cache miss trước sẽ ấn định giá lưu trong dict cho mọi quãng đường khác làm tròn về cùng khóa đó).
- **Ví dụ hai thứ tự hỏi giá cho kết quả khác nhau với cùng khóa `(5.2, "Bike")` (`surge = 1.0`, giá gốc `13000`, đơn giá `4300`/km):**
  - *Thứ tự 1:* Hỏi `5.2` km trước rồi `5.24` km sau. Lần đầu tính `(13000 + 4300 * 5.2) = 35360` → làm tròn tới 100 thành **`35400`**, lưu vào `(5.2, "Bike")`. Lần hỏi `5.24` sau trúng cache nên cũng nhận **`35400`**.
  - *Thứ tự 2:* Hỏi `5.24` km trước rồi `5.2` km sau. Lần đầu tính `(13000 + 4300 * 5.24) = 35532` → làm tròn tới 100 thành **`35500`**, lưu vào `(5.2, "Bike")`. Lần hỏi `5.2` sau trúng cache nên cũng nhận **`35500`**.
- Gọi dịch vụ với quãng đường đã làm tròn (`rounded = round(distance_km, 1)`) đảm bảo cả hai thứ tự đều luôn cho giá nhất quán là **`35400`**.

## 5. clear và clear()

- **Vì sao không xóa gì và không báo lỗi:** Trong Python, tên phương thức không kèm ngoặc `self._cache.clear` chỉ là một **biểu thức tham chiếu tới đối tượng phương thức** chứ không hề gọi (thực thi) phương thức đó. Cú pháp này hoàn toàn hợp lệ trong Python nên trình thông dịch chỉ trả về tham chiếu rồi bỏ đi mà không phát sinh lỗi nào. Do đó `_cache` vẫn giữ nguyên toàn bộ giá giờ thường cũ sau `reset()`.
- **Cách sửa:** Thêm cặp dấu ngoặc `()` để gọi phương thức: `self._cache.clear()`.

## 6. Số lần gọi dịch vụ, thời gian tiết kiệm

Toàn bộ kịch bản trong `bao_gia.py` thực hiện tổng cộng `1 + 1 + 1 + 1 + 1000 + 1 = 1.005` lần gọi `cache.quote(...)`:

- **Sau khi sửa (có bộ nhớ đệm):** Gọi dịch vụ **`4` lần** (`3` lần trước `reset()` cho các khóa `(5.2, "Bike")`, `(5.2, "Car")`, `(5.8, "Bike")`; cộng `1` lần sau `reset()` cho `(5.2, "Car")` ở giờ cao điểm).
- **Không có bộ nhớ đệm:** Gọi dịch vụ **`1.005` lần**.
- **Số lần gọi tiết kiệm được:** `1.005 - 4 = 1.001` lần.
- **Thời gian tiết kiệm được (với `300 ms`/lần gọi):**
  - Không có cache: `1.005 * 300 ms = 301.500 ms = 301,5 giây` (5 phút 1,5 giây).
  - Có cache: `4 * 300 ms = 1.200 ms = 1,2 giây`.
  - Tiết kiệm: `1.001 * 300 ms = 300.300 ms = 300,3 giây` (**5 phút 0,3 giây**, giảm khoảng **99,6%** thời gian chờ).

## 7. Kích thước bộ nhớ đệm

- **Bộ nhớ đệm có lớn mãi không?** Trong vận hành bình thường theo đặc tả, cache được xóa sạch mỗi khi `surge` đổi thông qua `reset()`, và số mức quãng đường thực tế cũng có hạn nên không tăng mãi. Tuy nhiên, `QuoteCache` hiện **chưa đặt trần kích thước** (chưa có cơ chế tự loại bỏ mục cũ như LRU/TTL), nên nếu `surge` giữ nguyên rất lâu mà có quá nhiều quãng đường tùy ý thì dung lượng bộ nhớ sẽ tăng dần theo số khóa khác nhau từng xuất hiện.
- **Ước lượng số khóa tối đa (`0,1` đến `50` km, bước `0,1 km`, `2` loại xe):**
  - Số mức quãng đường: `(50,0 - 0,1) / 0,1 + 1 = 500` mức.
  - Số khóa tối đa: `500 * 2 = 1.000` khóa (chiếm rất ít RAM).
- **Khi nào bộ nhớ đệm không đáng dùng?**
  - Khi các truy vấn ít lặp lại (tỷ lệ trúng cache thấp), ví dụ đưa thêm thông tin quá chi tiết vào khóa như tọa độ GPS lẻ hoặc mã từng khách hàng.
  - Khi dữ liệu gốc đổi liên tục (ví dụ `surge` thay đổi mỗi vài giây làm `reset()` bị gọi liên tục, giá vừa lưu đã phải xóa).
  - Khi hàm tính giá gốc đã chạy rất nhanh và rẻ (rẻ hơn chi phí quản lý bộ nhớ đệm và đồng bộ hóa xóa cache).

## 8. Bộ dữ liệu thử

| Dữ liệu | Kết quả mong đợi | Sau khi sửa |
|---|---|---|
| 1. Cùng quãng đường hai loại xe: `quote(5.2, "Bike")`, `quote(5.2, "Car")` (`surge = 1.0`) | `35400`, `90700`; `calls = 2`, `size() = 2` | `35400`, `90700`; `calls = 2`, `size() = 2` |
| 2. Hai quãng đường làm tròn về cùng `0,1 km`: `quote(5.2, "Bike")`, `quote(5.24, "Bike")` (`surge = 1.0`) | Cả hai `35400`; `calls = 1`, `size() = 1` (bất kể thứ tự gọi) | Cả hai `35400`; `calls = 1`, `size() = 1` |
| 3. Hỏi lại sau `reset()`: `quote(5.2, "Car")` (`surge = 1.0`), đặt `surge = 1.5`, gọi `reset()`, hỏi lại `quote(5.2, "Car")` | Trước reset `90700`; sau reset `size() = 0`; lần hai `136100`, `calls = 2`, `size() = 1` | Trước reset `90700`; sau reset `size() = 0`; lần hai `136100`, `calls = 2`, `size() = 1` |
| 4. Giờ cao điểm đổi mà không `reset()`: `quote(5.2, "Car")` (`surge = 1.0`), đặt `surge = 1.5`, không gọi `reset()`, hỏi lại `quote(5.2, "Car")` | Vẫn trả giá cũ `90700` (dữ liệu lỗi thời do chưa xóa cache), `calls = 1`, `size() = 1` | Vẫn trả `90700`, `calls = 1`, `size() = 1` (cho thấy bên gọi bắt buộc phải gọi `reset()` khi đổi `surge`) |
| 5. 1.000 lần hỏi cùng khóa: lặp 1.000 lần `quote(5.2, "Car")` (`surge = 1.0`) | Đều trả `90700`; `calls = 1`, `size() = 1` | Đều trả `90700`; `calls = 1`, `size() = 1` |