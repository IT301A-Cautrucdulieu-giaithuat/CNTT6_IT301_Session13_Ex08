"""Bộ nhớ đệm báo giá cước Xanh SM: tránh gọi lại dịch vụ tính giá cho cùng một yêu cầu."""


class PricingService:
    """Có sẵn. Mô phỏng dịch vụ tính giá: mỗi lần gọi tốn thời gian và chi phí, nên đếm số lần gọi."""

    BASE = {"Bike": 13000, "Car": 20000}
    PER_KM = {"Bike": 4300, "Car": 13600}

    def __init__(self):
        self.calls = 0
        self.surge = 1.0

    def price(self, distance_km, vehicle):
        """Có sẵn. Cước (đồng, làm tròn tới 100) cho quãng đường và loại xe, nhân hệ số giờ cao điểm."""
        self.calls += 1
        raw = (self.BASE[vehicle] + self.PER_KM[vehicle] * distance_km) * self.surge
        return int(round(raw / 100)) * 100


class QuoteCache:
    # Bộ nhớ đệm báo giá. Khóa là (quãng đường làm tròn tới 0,1 km, loại xe).
    # quote: khóa đã có thì trả giá đã lưu; chưa có thì gọi dịch vụ (với quãng đường đã làm tròn), lưu rồi trả.
    # reset(): xóa hết giá đã lưu (gọi khi hệ số giờ cao điểm thay đổi).
    def __init__(self, service):
        self._service = service
        self._cache = {}

    def quote(self, distance_km, vehicle):
        rounded = round(distance_km, 1)
        key = (rounded, vehicle)
        if key not in self._cache:
            self._cache[key] = self._service.price(rounded, vehicle)
        return self._cache[key]

    def reset(self):
        self._cache.clear()

    def size(self):
        return len(self._cache)


if __name__ == "__main__":
    service = PricingService()
    cache = QuoteCache(service)
    print("Bike 5.2 km:", cache.quote(5.2, "Bike"), "| Car 5.2 km:", cache.quote(5.2, "Car"))
    print("Bike 5.8 km:", cache.quote(5.8, "Bike"), "| Bike 5.24 km:", cache.quote(5.24, "Bike"))
    for _ in range(1000):
        cache.quote(5.2, "Car")
    print("Số lần gọi dịch vụ:", service.calls, "| số giá đã lưu:", cache.size())
    service.surge = 1.5
    cache.reset()
    print("Giờ cao điểm, Car 5.2 km:", cache.quote(5.2, "Car"), "| giá đã lưu:", cache.size())