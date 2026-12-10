"""3 tài liệu demo tự nạp ở lần chạy đầu tiên."""
from database import db
from .chunker import chunk_pages

SEED_DOCS = [
    {"file_name": "chinh-sach-doi-tra-san-tmdt-2026.md", "pages": [
"""# CHÍNH SÁCH VẬN HÀNH & ĐỔI TRẢ SÀN TMĐT 2026

Điều 1. Phạm vi áp dụng
Chính sách này áp dụng cho mọi đơn hàng đặt trên sàn thương mại điện tử từ ngày 01/01/2026, bao gồm hàng do nhà bán và hàng do sàn trực tiếp bán. Người mua được xem là đã đồng ý với chính sách khi bấm nút Đặt hàng.

Điều 2. Thời hạn đổi trả
Người mua được đổi hoặc trả hàng trong vòng 7 ngày kể từ ngày nhận hàng thành công đối với hàng thông thường. Hàng điện tử và điện gia dụng có thời hạn đổi trả 15 ngày nếu lỗi do nhà sản xuất. Thực phẩm tươi sống và hàng dễ hỏng chỉ được hoàn tiền khi báo lỗi trong vòng 24 giờ.

Điều 3. Điều kiện sản phẩm đổi trả
Sản phẩm phải còn nguyên tem nhãn, bao bì và phụ kiện đi kèm. Người mua cần cung cấp video mở hộp (unboxing) làm bằng chứng. Sản phẩm đã qua sử dụng, hư hỏng do người dùng hoặc thuộc nhóm hàng không đổi trả (đồ lót, mỹ phẩm đã mở seal, thẻ cào, voucher) sẽ bị từ chối.""",
"""Điều 4. Hoàn tiền
Sau khi kho xác nhận đã nhận hàng hoàn, sàn hoàn tiền trong 3-5 ngày làm việc về ví của sàn hoặc 7-10 ngày làm việc về thẻ ngân hàng. Đơn thanh toán khi nhận hàng (COD) được hoàn về tài khoản ngân hàng mà người mua đã đăng ký.

Điều 5. Phí vận chuyển đổi trả
Sàn miễn phí vận chuyển chiều trả nếu lỗi thuộc về nhà bán (sai mẫu, thiếu hàng, hàng lỗi). Nếu người mua đổi ý, phí vận chuyển chiều trả do người mua chịu, tối đa 30.000đ được khấu trừ trực tiếp vào tiền hoàn.

Điều 6. Giao hàng
Nội thành Hà Nội và TP.HCM giao trong 24 giờ; các tỉnh khác 2-4 ngày làm việc; vùng xa và hải đảo tối đa 7 ngày. Đơn hàng trị giá trên 500.000đ được miễn phí vận chuyển.

Điều 7. Khiếu nại
Người mua gửi khiếu nại qua hotline 1900 1234 hoặc mục Hỗ trợ trong ứng dụng; sàn phản hồi trong 48 giờ và giải quyết tranh chấp tối đa 10 ngày làm việc."""]},
    {"file_name": "quy-che-dao-tao-tin-chi.md", "pages": [
"""# QUY CHẾ ĐÀO TẠO THEO HỌC CHẾ TÍN CHỈ

Chương I. Quy định chung

Điều 1. Tín chỉ và khối lượng học tập
Một tín chỉ tương đương 15 tiết học lý thuyết hoặc 30 tiết thực hành, thí nghiệm. Chương trình cử nhân gồm 130 tín chỉ, thời gian đào tạo chuẩn là 4 năm và tối đa 8 năm.

Điều 2. Đăng ký học phần
Mỗi học kỳ chính sinh viên đăng ký tối thiểu 14 tín chỉ và tối đa 24 tín chỉ. Sinh viên xếp loại học lực yếu chỉ được đăng ký tối đa 14 tín chỉ. Học kỳ hè không bắt buộc, tối đa 10 tín chỉ.

Điều 3. Điều kiện dự thi
Sinh viên phải tham dự ít nhất 80% số tiết của học phần mới đủ điều kiện dự thi cuối kỳ. Học phần có điểm quá trình dưới 4,0 không được dự thi lần 1.""",
"""Chương II. Đánh giá kết quả

Điều 4. Thang điểm
Điểm học phần gồm 30% điểm quá trình và 70% điểm thi cuối kỳ (trừ học phần thực hành). Điểm quy đổi: A (8,5-10) tương ứng 4,0; B (7,0-8,4) tương ứng 3,0; C (5,5-6,9) tương ứng 2,0; D (4,0-5,4) tương ứng 1,0; F dưới 4,0 là không đạt.

Điều 5. Học lại và cải thiện điểm
Học phần điểm F bắt buộc học lại. Sinh viên được học cải thiện học phần điểm D hoặc C, điểm cao nhất được tính vào GPA.

Điều 6. Xét tốt nghiệp
Sinh viên được xét tốt nghiệp khi tích lũy đủ 130 tín chỉ, GPA tích lũy từ 2,0 trở lên, đạt chuẩn đầu ra ngoại ngữ (IELTS 5.5 hoặc tương đương) và hoàn thành đồ án tốt nghiệp. Hạng tốt nghiệp: Xuất sắc từ 3,6; Giỏi từ 3,2; Khá từ 2,5; Trung bình từ 2,0.

Điều 7. Cảnh báo học vụ
Sinh viên bị cảnh báo học vụ khi GPA học kỳ dưới 1,0 hoặc nợ quá 24 tín chỉ không đạt. Bị buộc thôi học khi bị cảnh báo 3 lần liên tiếp."""]},
    {"file_name": "kien-truc-microservices.md", "pages": [
"""# TÀI LIỆU KIẾN TRÚC HỆ THỐNG MICROSERVICES

1. Tổng quan kiến trúc
Hệ thống gồm 6 dịch vụ độc lập: API Gateway, Auth Service, Order Service, Payment Service, Inventory Service và Notification Service. Mỗi dịch vụ có cơ sở dữ liệu riêng (database-per-service) và được triển khai trên Kubernetes bằng Docker container.

2. API Gateway và xác thực
API Gateway là điểm vào duy nhất, chịu trách nhiệm định tuyến, giới hạn tốc độ 100 request mỗi phút cho mỗi IP và xác thực JWT. Auth Service cấp access token hết hạn sau 15 phút và refresh token hết hạn sau 7 ngày.

3. Giao tiếp giữa các dịch vụ
Giao tiếp đồng bộ dùng REST hoặc gRPC cho truy vấn cần phản hồi tức thì. Giao tiếp bất đồng bộ dùng Apache Kafka cho các sự kiện như OrderCreated, PaymentCompleted. Mỗi tin nhắn Kafka được giữ 7 ngày và consumer xử lý theo cơ chế at-least-once, nên cần thiết kế idempotent.""",
"""4. Cơ sở dữ liệu và bộ nhớ đệm
Order Service và Payment Service dùng PostgreSQL 15, Inventory Service dùng MongoDB. Redis được dùng làm bộ nhớ đệm với TTL mặc định 300 giây cho dữ liệu danh mục sản phẩm.

5. Xử lý lỗi và khả năng chịu lỗi
Mỗi lời gọi liên dịch vụ dùng Circuit Breaker: mở mạch sau 5 lỗi liên tiếp và thử lại sau 30 giây. Giao dịch phân tán dùng mẫu Saga (choreography) thay cho two-phase commit; khi thanh toán thất bại, Inventory Service tự động hoàn kho thông qua sự kiện bù trừ.

6. Giám sát và triển khai
Log tập trung bằng ELK Stack, metric bằng Prometheus và Grafana, tracing bằng Jaeger. Mục tiêu SLA là 99,9% uptime, thời gian phản hồi p95 dưới 300 ms. Triển khai theo chiến lược rolling update, có thể rollback trong vòng 5 phút."""]},
]


def seed_if_needed() -> bool:
    if db.get_meta("seeded"):
        return False
    for d in SEED_DOCS:
        pages = list(enumerate(d["pages"], 1))
        did = db.add_document(d["file_name"], sum(len(p.encode()) for p in d["pages"]), len(pages), is_demo=True)
        db.add_chunks(chunk_pages(pages, did, d["file_name"]))
    db.set_meta("seeded", "1")
    return True
