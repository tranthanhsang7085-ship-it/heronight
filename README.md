# OTP Lab · A16 · v1.1.2

Ứng dụng thực hành của học phần Bảo mật thông tin CMP174. Python sinh và kiểm tra TOTP/HOTP. Giao diện tiếng Việt chạy trong trình duyệt ngay trên máy. Mỗi thành viên có thể dùng cùng mã nguồn trên máy riêng. Không dùng cho tài khoản thật hoặc triển khai lên Internet.

## Chạy trên Windows

1. Giải nén toàn bộ tệp ZIP bằng **Extract All**. Mở thư mục có tệp `app.py`.
2. Nếu máy chưa có Python, cài [Python 3 cho Windows](https://www.python.org/downloads/windows/). Khuyến nghị Python 3.12. Nếu trình cài có tùy chọn **Add python.exe to PATH**, hãy chọn mục đó.
3. Nhấp đúp **CHAY_WINDOWS.bat**. Ứng dụng mở trình duyệt mặc định. Nếu trình duyệt không tự mở, chép địa chỉ http://127.0.0.1 kèm cổng được in trong cửa sổ lệnh. Giữ cửa sổ này mở trong suốt buổi thử.
4. Muốn dừng, nhấn Ctrl+C trong cửa sổ lệnh. Xuất kết quả trước khi dừng. Lần chạy mới sinh khóa khác và cần ghép lại điện thoại.

Có thể mở PowerShell trong thư mục vừa giải nén và chạy trực tiếp bằng các lệnh sau.

```powershell
py -3 --version
py -3 app.py
```

Nếu máy không nhận lệnh py, dùng `python app.py`. Trên macOS/Linux dùng `python3 app.py`. Cần Python 3.10 trở lên và trình duyệt Edge, Chrome hoặc Firefox phiên bản gần đây. Không mở trực tiếp tệp HTML. Không cần Docker, dịch vụ SMS, tài khoản Google, cơ sở dữ liệu, Node.js hay pip để chạy từ gói đầy đủ.

**Tài khoản Demo 2FA** có tên đăng nhập `demo`. Bạn tự đặt mật khẩu thử khi tạo tài khoản. Mỗi lần mở tiến trình Python mới, cần ghép lại. Các thẻ trình duyệt chung một máy chủ dùng cùng tài khoản và cùng trạng thái của bộ sinh minh họa. Vé đăng nhập chỉ nằm trong bộ nhớ của trang đã xác thực. Chỉ mở trên máy cá nhân tin cậy. Trình duyệt không gửi khóa cho dịch vụ QR bên ngoài.

## Demo 2FA trong v1.1.2

Khi ghép điện thoại và đăng nhập bằng HOTP, ban đầu bạn chỉ cần nhập một mã. Liên kết **Đồng bộ lại HOTP bằng 2 mã** chỉ xuất hiện khi máy chủ từ chối mã HOTP. Bạn vẫn có thể thử lại bằng một mã. Nhập thiếu chữ số hoặc nhập sai TOTP sẽ không làm xuất hiện liên kết này.

- **Demo 2FA → TOTP** chỉ nhận mã của đúng bước 30 giây tại lúc Python xử lý yêu cầu, gồm cả bước ghép. Mã gõ sẵn ở bước trước sẽ bị từ chối khi gửi sang bước mới. Đồng hồ “Đổi mã sau” khác với thời gian cho phép hoàn thành ghép hoặc đăng nhập. Chọn đồng bộ giờ tự động trên cả điện thoại và máy tính trước khi thử. Thẻ Xác thực cũ vẫn cho phép lệch ±1 bước. Thẻ Thực nghiệm vẫn so sánh cả hai chính sách.
- **Demo 2FA → HOTP** dùng bộ đếm. Mã không tự đổi theo 30 giây. Khi ghép, dùng đúng mục LOGIN-HOTP có hậu tố trùng với tên trên web. Nếu ứng dụng chưa hiện mã, nhấn tạo mã một lần. Sau khi ghép thành công, tạo mã mới cho lần đăng nhập tiếp theo.
- Nếu mã bị từ chối sau khi bạn bấm tạo mã nhiều lần, chọn **Đồng bộ lại HOTP bằng 2 mã**. Nhập một mã mới chưa dùng, sau đó bấm tạo mã đúng một lần và nhập mã kế tiếp vào ô thứ hai. Gửi cả hai cùng lúc. Nếu hai mã hợp lệ, chúng đã được dùng. Khi đăng nhập lần sau, tạo mã mới. Không gửi mã hoặc ảnh màn hình chứa khóa cho người khác.
- Nếu điện thoại hiển thị mã tự đổi sau 30 giây cho HOTP, kiểm tra xem bạn đã mở đúng Google Authenticator và chọn đúng mục LOGIN-HOTP của phiên ghép chưa. Nếu ứng dụng có chức năng nhập khóa thủ công, trong bước ghép chọn **Không quét được HOTP? Nhập khóa thủ công**, chọn loại **Theo bộ đếm / Counter based** trên điện thoại, nhập khóa riêng cho phiên đó rồi ẩn khóa. Mục này chỉ hiện trong lúc ghép HOTP. Nếu điện thoại không có chế độ theo bộ đếm, dùng trình xác thực hỗ trợ HOTP. Đừng nhập mã TOTP vào màn hình HOTP.
- Nếu đã tạo quá nhiều mã trong khi ghép, chọn Hủy thiết lập và tạo QR mới. Khi đã kích hoạt, nếu mất thiết bị thử hoặc cần thay phương thức, xuất CSV rồi khởi động lại ứng dụng. Dừng Python sẽ xóa tài khoản thử và khóa trong RAM.

## Cách sử dụng Demo 2FA

1. Đóng cửa sổ Python cũ sau khi lưu CSV. Giải nén bản mới vào thư mục riêng và chạy **CHAY_WINDOWS.bat**. Mở **Demo 2FA**. Tab **Xác thực** vẫn dùng để minh họa thuật toán, độc lập với đăng nhập.
2. Giữ tên `demo`. Tự đặt mật khẩu thử từ 8 đến 64 ký tự, không dùng lại mật khẩu thật. Chọn **TOTP** để thử với Google Authenticator. Chọn **Tạo mã QR**. Mỗi lần chạy chỉ tạo một tài khoản với một phương thức.
3. Trong Google Authenticator, bấm dấu +, quét QR và tìm mục A16 có tên bắt đầu bằng **LOGIN-TOTP**. Dùng đúng mục mới tạo. QR của thẻ Xác thực và các lần chạy trước không dùng được ở đây. Giữ kín toàn bộ QR. Nhập mã và bấm **Xác nhận thiết bị** trong 3 phút. Nếu hủy, cần quét lại mã mới.
4. Nhập tên đăng nhập và mật khẩu vừa đặt, nhấn **Tiếp tục**. Chờ điện thoại chuyển sang mã tiếp theo vì mã xác nhận thiết bị đã được dùng. Nhập mã mới trong 2 phút. Khi thành công, trang tài khoản hiện tên, thiết bị và giờ đăng nhập. Bấm **Đăng xuất** khi kết thúc.
5. Để thử việc từ chối dùng lại, đăng nhập lại ngay sau khi đăng xuất và nhập chính mã vừa dùng khi vẫn còn trong bước đó. Ghi nhận thông báo từ chối. Sau đó dùng mã mới. Với HOTP, tạo mã kế tiếp bằng thao tác trên ứng dụng hỗ trợ HOTP.
6. Mật khẩu sai 5 lần liên tiếp sẽ khóa tạm 30 giây. Bộ kiểm tra OTP có giới hạn tương tự. Phiên đã đăng nhập kéo dài tối đa 10 phút. Tải lại trang sẽ làm mất vé trong tab. Nếu đã tải lại khi đang ghép, chờ tối đa 3 phút hoặc mở lại Python. Khi quên mật khẩu hoặc muốn đổi phương thức, lưu CSV rồi dừng và chạy lại Python để bắt đầu từ đầu.

**Khi quay video**, thực hiện khâu ghép QR trước, đăng xuất rồi bắt đầu quay từ trang nhập mật khẩu. Che mã cá nhân và QR. Khi dừng Python, khóa trên máy bị xóa nhưng mục A16 có thể còn trên điện thoại. Chỉ xóa mục thử đã xác định đúng tên.

## Làm quen trong hai phút

- Chọn **TOTP**. Nhấn **Sao chép mã**, bấm vào ô nhập rồi nhấn Ctrl+V và **Xác thực mã**. Nếu trình duyệt chặn sao chép, gõ 6 số bằng tay. Khi đã thành công, dán lại đúng mã vừa dùng. Lần thứ hai phải bị từ chối. Chờ sang bước 30 giây mới để thử mã mới.
- Chọn **HOTP** và lặp lại. Sau một lần thành công, bộ đếm tăng và mã trên máy đổi ngay. Bộ đếm không phụ thuộc vào đồng hồ.
- **Đối chiếu RFC** chạy 10 mẫu HOTP và 18 mẫu TOTP. Bấm **Xuất CSV**. Nếu mở trong Excel, nhập qua Data → From Text/CSV, chọn UTF-8, dấu phẩy và đặt hai cột mã ở dạng Text để giữ số 0 đầu.
- **Thực nghiệm** → chọn 30 lượt → **Chạy thực nghiệm**. Xem cả hai biểu đồ và bảng. Bấm **Xuất CSV** trước khi đổi số lượt. Khi thay đổi lựa chọn, dữ liệu cũ trên màn hình được xóa và cần chạy lại. Tên tệp có số lượt và giờ UTC.
- **So sánh SMS** cung cấp phân tích có nguồn về rủi ro chuyển SIM trái phép. Không có dịch vụ gửi tin nhắn hay số liệu tốc độ SMS trong bản này.

## Ghép Google Authenticator ở thẻ Xác thực

1. Bật thời gian tự động trên điện thoại và máy tính. Chọn TOTP trước.
2. Trên máy tính chọn **Ghép điện thoại** → **Tạo mã QR**. Việc này tạo khóa riêng, xóa lịch sử của chế độ đang chọn và ngừng hiển thị OTP trên máy.
3. Mở Google Authenticator trên điện thoại, bấm dấu +, chọn quét mã QR. Dùng mục thử A16 có đúng tên phiên. Để tránh đồng bộ dữ liệu thử, có thể dùng Authenticator không đăng nhập. Tuyệt đối không quét QR từ tài khoản thật vào bản demo.
4. Bấm **Đã quét, nhập mã**, nhập 6 chữ số từ điện thoại. Chỉ khi mã đầu tiên đúng thì phiên được ghi nhận đã kết nối. QR tự ẩn sau 60 giây và có thể mở lại trước lần xác thực thành công đầu tiên. Khi quay video, che toàn bộ QR và tránh ghi hình thông tin cá nhân.
5. HOTP dùng QR riêng. Nếu ứng dụng trên điện thoại hỗ trợ HOTP, tạo mã kế tiếp khi cần. Nếu thiết bị không nhận HOTP, dùng bộ sinh HOTP trên máy và ghi rõ môi trường đã thử. Không ghép cùng một QR cho cả nhóm.
6. Muốn chuyển về bộ sinh trên máy, bấm **Dùng mã trên máy** và xác nhận. Xóa riêng mục thử A16 cũ trên điện thoại sau khi hoàn tất. Đặt lại phiên chỉ ảnh hưởng phương thức đang chọn.

Nếu mã bị từ chối, kiểm tra đúng tên phiên và chế độ. Với TOTP, thử mã của bước mới. Với HOTP, nếu đã tạo quá nhiều mã liên tiếp trên điện thoại, ghép lại một phiên thử mới. Sau 5 lần sai liên tiếp, ứng dụng tạm khóa phương thức đó 30 giây.

## Kiểm tra và cấu trúc

Tại thư mục có app.py, chạy `python -m unittest discover -s tests -v`. Trên Windows có thể thay python bằng py -3. Thêm `--no-browser` sau app.py nếu tự mở trình duyệt. Cổng mặc định được hệ điều hành chọn. Có thể đặt bằng `--port 8765`.

| Đường dẫn | Vai trò |
| --- | --- |
| otp.py | Tự triển khai HOTP/TOTP bằng HMAC của Python và kiểm tra trạng thái |
| app.py | HTTP cục bộ, ghép QR, tạo phiên, lịch sử, kiểm soát yêu cầu đồng thời |
| login.py | Đăng ký thiết bị, kiểm tra mật khẩu, OTP, thời hạn và đăng xuất phía máy chủ |
| experiments.py | Bộ mẫu RFC, mô phỏng lệch giờ và đối chứng dùng lại |
| web/ | HTML, CSS, JavaScript và biểu tượng do dự án tạo |
| tests/ | Kiểm thử tự động, gồm cả yêu cầu đồng thời và API cục bộ |
| docs/THUC_NGHIEM.md | Cách lấy minh chứng, quy ước đo và giới hạn |
| vendor/ | Gói Segno 1.6.6 nguyên bản và giấy phép BSD, dùng để tạo QR ngoại tuyến |

Bản đầy đủ dùng trực tiếp tệp wheel trong vendor sau khi kiểm tra SHA-256. Nếu nhóm chủ động bỏ wheel, cần cài `python -m pip install --require-hashes -r requirements.txt` trước khi chạy. Không được đổi tên wheel. Tham khảo [Segno trên PyPI](https://pypi.org/project/segno/1.6.6/).

## Phạm vi và bàn giao

Đây là mô hình thực hành một người dùng, cho phép đặt lại và tạo khóa trên máy. Không dùng làm dịch vụ đăng nhập thật. Không lưu khóa hoặc lịch sử sau khi thoát. Người có quyền truy cập máy có thể thao tác với phiên. Không chia sẻ cổng ra mạng. Dữ liệu minh họa trên máy được đặt cạnh ô xác thực để học và không chứng minh hai yếu tố độc lập. Phần B nên chụp kết quả từ lần chạy riêng, ghi phiên bản và thông số, không đưa ảnh QR, mã cá nhân hay tệp cấu hình bí mật lên GitHub.

Trong repo chung, giữ nguyên quy ước của nhóm trưởng. Sao chép các tệp nguồn, thư mục web, vendor, tests, docs và tệp cấu hình vào vị trí thống nhất. Giữ các thay đổi có sẵn. Xem lại trước khi commit. Ghi nhận các mốc công việc thực tế như tích hợp, kiểm thử trên thiết bị và sửa lỗi. Không tạo lịch sử giả.

Nhóm cần khai báo sử dụng AI ở Lời cam đoan và phiếu nộp. ChatGPT đã hỗ trợ tạo mã nguồn, giao diện, kiểm thử và hướng dẫn. Ghi thêm các bước chính nhóm đã kiểm tra và điều chỉnh.
