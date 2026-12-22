# Sổ tay thực nghiệm A16

## Phần A · Mục 3.1–3.3

Thông số trong bảng dưới đây mô tả thẻ Xác thực. Xem tiếp mục Demo đăng nhập để phân biệt chính sách thời gian.

Phiên do Python quản lý trên máy. Trình duyệt gửi mã nhập tới bộ kiểm tra cục bộ. Ở chế độ điện thoại, QR cung cấp khóa thử cho thiết bị. Thiết bị tự sinh OTP, người dùng nhập OTP và Python kiểm tra rồi cập nhật trạng thái nếu hợp lệ. Google Authenticator không cần truy cập máy chủ qua mạng.

| Thành phần | Cấu hình của v1.1.2 |
| --- | --- |
| Khóa | 20 byte ngẫu nhiên cho từng phiên và từng phương thức, chỉ lưu trong RAM phía Python |
| Mã tương tác | HMAC-SHA-1, 6 chữ số |
| TOTP | T0 bằng 0, bước 30 giây. So khớp bước hiện tại và hai bước liền kề, chỉ chấp nhận bước mới hơn bước đã dùng |
| HOTP | Khởi đầu 0. Kiểm tra bộ đếm kế tiếp và tối đa 4 vị trí tiếp sau. Giá trị đã dùng không được chấp nhận lại ngay |
| Chống dùng lại | Kiểm tra và cập nhật dưới cùng một khóa đồng bộ. Hai yêu cầu đồng thời cho cùng một mã không thể cùng thành công |
| Lịch sử | Tối đa 100 lượt gần nhất mỗi chế độ, không lưu mã đã nhập. Xuất giờ UTC, giao diện dùng giờ máy |
| Tạm khóa | 5 lần gửi sai mã 6 chữ số liên tiếp thì chờ 30 giây. Đặt lại tạo phiên thử mới |

Chụp màn hình giao diện chính, kết quả xác thực, bảng đối chiếu RFC và ghi thông tin hệ điều hành, Python, trình duyệt, phiên bản ứng dụng, commit nếu có. Chụp trong chế độ thử trên máy. Không công bố QR.

TOTP mẫu RFC dùng 8 chữ số, khóa mẫu 20/32/64 byte theo SHA-1/256/512 và 6 mốc Unix. HOTP dùng 6 chữ số với 10 bộ đếm từ 0 đến 9. Bảng mẫu công khai kiểm tra tính đúng của phép sinh mã. Bảng này không chứng nhận toàn bộ ứng dụng an toàn.

## Demo đăng nhập của phần A

Trình duyệt gửi yêu cầu đến Python qua địa chỉ loopback. Một tài khoản thử được khởi tạo bằng mật khẩu do người dùng đặt và một khóa OTP mới. Khóa này độc lập với thẻ Xác thực. Bộ tạo QR đóng gói thông tin để Google Authenticator sinh mã cục bộ. Máy chủ kiểm tra mã đầu tiên để xác nhận ghép thiết bị.

- Mật khẩu được kiểm tra bằng PBKDF2-HMAC-SHA256 với 600.000 vòng và salt ngẫu nhiên 16 byte. Máy chủ lưu giá trị dẫn xuất trong bộ nhớ. Không có mật khẩu mặc định.
- Sau khi kiểm tra mật khẩu, máy chủ cấp vé chờ OTP trong 120 giây. Chỉ sau khi OTP hợp lệ mới có phiên xem thông tin tài khoản. Vé được thay sau từng bước. Đăng xuất hủy phiên ở máy chủ. Phiên tự hết hạn sau 600 giây.
- Chọn minh chứng trong ba tình huống gồm mật khẩu sai, OTP vừa dùng bị từ chối và đăng nhập thành công với mã mới. Không chụp QR. Luồng này không ghi vào lịch sử của thẻ Xác thực.
- Giới hạn của bản cục bộ gồm một người dùng, mất trạng thái khi dừng ứng dụng và không có khôi phục tài khoản. Người có quyền kiểm soát máy có thể can thiệp tiến trình. Không công bố dịch vụ này lên Internet hoặc dùng cho người dùng thật.

### Kiểm tra giao diện Demo 2FA ở bản 1.1.2

| Tình huống | Điều kiện thử | Kết quả mong đợi |
| --- | --- | --- |
| TOTP giữ mã cũ | Nhập mã chưa dùng, đợi sang bước kế tiếp rồi gửi khi vé đăng nhập còn hạn | Từ chối. Mã mới vẫn có thể xác thực trong cùng phiên chờ |
| TOTP còn hiệu lực | Dùng mã chưa dùng trong bước hiện tại | Đăng nhập thành công |
| HOTP bình thường | Dùng mã tương ứng bộ đếm hiện tại, sau đó tạo mã khác để đăng nhập | Kích hoạt và đăng nhập thành công |
| HOTP khi bắt đầu | Mở bước ghép hoặc bước nhập OTP khi đăng nhập. Thử nhập thiếu chữ số | Chỉ có ô nhập một mã. Nhập thiếu chỉ hiện lời nhắc, chưa đề nghị đồng bộ |
| HOTP bị từ chối | Tại bước ghép hoặc đăng nhập, bỏ qua 6 mã chưa dùng rồi gửi mã kế tiếp | Hiện liên kết đồng bộ. Vẫn có thể nhập một mã, hoặc mở ô thứ hai rồi quay lại một mã |
| HOTP bắt đầu lại | Sau khi liên kết xuất hiện, hủy bước hiện tại rồi bắt đầu lại | Liên kết và ô nhập mã thứ hai được ẩn |
| TOTP bị từ chối | Gửi mã TOTP của chu kỳ trước | Không hiện tùy chọn đồng bộ HOTP |
| HOTP lệch bộ đếm | Sau khi mã bị từ chối, chọn đồng bộ và nhập hai mã mới liên tiếp | Chỉ chấp nhận một cặp đúng thứ tự, đánh dấu cả hai đã dùng |
| HOTP dùng lại | Nhập lại mã thứ hai vừa dùng | Từ chối, có thể đăng nhập với mã kế tiếp |

Trong Demo 2FA, TOTP chỉ kiểm tra đúng một bước tại thời điểm máy chủ xử lý (window=0), kể cả khi ghép. Thời lượng một bước là 30 giây theo mốc Unix, không tính từ lúc gõ. Thời hạn ghép 180 giây và thời hạn nhập OTP sau mật khẩu 120 giây là các giới hạn khác. HOTP dùng một mã kiểm tra tối đa 5 vị trí mới như trước. Chế độ đồng bộ yêu cầu hai mã khác nhau, liên tiếp, bắt đầu ở một trong 50 vị trí tiếp theo. Không lùi bộ đếm. Lần sai vẫn tính vào giới hạn thử. Số 50 là lựa chọn của bản thực hành. Thẻ Thực nghiệm dùng dữ liệu độc lập.

## Phần B · Mục 3.4–3.6

1. Chạy cùng phiên bản. Trong Thực nghiệm, chọn 30 lượt để lấy đủ 30 vị trí giây trong một bước TOTP. Ghi lại cấu hình, thời gian, hai bảng và CSV. Lưu biểu đồ và bảng trước khi đổi số lượt. CSV có số đếm, phần trăm, phiên bản, giờ UTC và mốc bắt đầu bước. Ô trống là chỉ số không áp dụng. Ở biểu đồ dùng lại mã, phần trăm thấp hơn nghĩa là ít lượt dùng lại được chấp nhận hơn.
2. Ở từng độ lệch, thời gian mô phỏng trên thiết bị bằng thời gian máy chủ cộng độ lệch. Mỗi lượt có khóa thử mới. Dùng cùng cặp mã và thời điểm cho chính sách đúng bước và chính sách cho phép ±1 bước. Phân biệt độ lệch theo giây với số bước chênh lệch. Không đổi đồng hồ Windows. 60 và 120 lượt lặp lại các pha thời gian với khóa mới.
3. Phép kiểm tra dùng lại chạy trong bộ thí nghiệm riêng. Sau khi sinh một mã, nhánh đối chứng không lưu trạng thái so khớp lại ở cùng bước hoặc bộ đếm. Nhánh bảo vệ gọi bộ xác thực của ứng dụng hai lần liên tiếp. Ghi riêng số lần thành công đầu tiên, số lần chấp nhận lại trước và sau. Không có nút vô hiệu hóa bảo vệ trên phiên điện thoại.
4. Để có minh chứng thủ công, ở mục Xác thực nhập cùng một mã thử hai lần liên tiếp. Đối với TOTP, làm trong cùng một bước khi còn đủ thời gian. Với HOTP, dùng lại mã đầu đã sao chép trước khi bộ đếm tăng. Xuất lịch sử, đối chiếu hai dòng. Một thông báo từ chối chung không phân biệt mã sai, mã cũ hoặc đã dùng, nên phải ghi rõ điều kiện thử.
5. Tỷ lệ chấp nhận = số lần được chấp nhận chia tổng số lượt thử rồi nhân 100%. Các lượt thử là mô phỏng có kiểm soát trên mã Python, không phải phép đo độc lập qua điện thoại hoặc mạng viễn thông. Không suy rộng thành xác suất bị tấn công.
6. Với SMS, tách phân tích từ tài liệu khỏi số liệu thực nghiệm. Đổi SIM trái phép có thể chuyển hướng tin nhắn xác thực. Cần xem cả kênh khôi phục tài khoản. Không làm thử trên số thuê bao thật.

## Tài liệu gốc

- [RFC 4226, mục 5, 7 và Phụ lục D](https://www.rfc-editor.org/rfc/rfc4226.html)
- [RFC 6238, mục 4, 5.2, 6 và Phụ lục B](https://www.rfc-editor.org/rfc/rfc6238.html)
- [Google Authenticator, định dạng URI của khóa](https://github.com/google/google-authenticator/wiki/Key-Uri-Format)
- [Google, hướng dẫn Authenticator](https://support.google.com/accounts/answer/1066447?hl=vi)
- [NIST SP 800-63B-4, mục 3.1.3 và 3.1.4](https://pages.nist.gov/800-63-4/sp800-63b.html)

- [OWASP, Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [OWASP, Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
