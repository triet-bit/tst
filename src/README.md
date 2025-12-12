# BTL: Symbolic and Algebraic Reasoning in Petri NetsMôn học: Mô hình hóa Toán học (Mathematical Modeling) - CO2011 1
## Giảng viên: TS. Trịnh Văn Giang 2
## Học kỳ: 1 (2025 - 2026) 


### Giới thiệu
Bài Tập Lớn này cài đặt các thuật toán phân tích mạng Petri (Petri Nets) 1-safe, kết hợp giữa các phương pháp duyệt không gian trạng thái tường minh (Explicit State Space Exploration) và phương pháp biểu tượng (Symbolic) sử dụng BDD (Binary Decision Diagrams) và ILP (Integer Linear Programming).Mục tiêu chính bao gồm:
1.Parser: Đọc và kiểm tra tính nhất quán của file PNML
2.Explicit Reachability: Tìm tập trạng thái đạt được bằng thuật toán BFS/DFS
3.Symbolic Reachability: Sử dụng BDD để biểu diễn không gian trạng thái lớn
4.Deadlock Detection: Phát hiện khóa chết (deadlock) dùng ILP kết hợp BDD
5.Optimization: Tìm trạng thái tối ưu hóa hàm mục tiêu tuyến tính trên tập Reachability

### Yêu cầu hệ thống (Prerequisites)Dự án được viết bằng Python 
Để chạy được chương trình, bạn cần cài đặt các thư viện sau:
1. Cài đặt thư viện PythonSử dụng pip để cài đặt các gói phụ thuộc: pip install pyeda pulp numpy
PyEDA: Dùng cho tính toán biểu tượng (BDD).
PuLP: Dùng cho quy hoạch tuyến tính nguyên (ILP) để tìm Deadlock.
Numpy: Hỗ trợ tính toán ma trận/vector trong bài toán tối ưu.
2. Cài đặt Graphviz (Quan trọng cho Task 3)
Task 3 có chức năng xuất ảnh minh họa BDD (.png). Bạn cần cài đặt Graphviz trên máy:Windows: Tải bộ cài từ Graphviz.org và thêm vào PATH: sudo apt-get install graphviz: brew install graphviz
Cấu trúc thư mụcPlaintext.
├── data/                   # Chứa các file input (.pnml)
│   ├── Test1.pnml
│   ├── Test2.pnml
│   └── Test_Spurious.pnml
├── Task1_Parser.py         # Task 1: Parser & Consistency Check
├── Task2_Explicit.py       # Task 2: Explicit Reachability (BFS)
├── Task3_Symbolic.py       # Task 3: Symbolic Reachability (BDD)
├── Task4_Deadlock.py       # Task 4: Deadlock Detection (ILP + BDD)
├── Task5_Optimize.py       # Task 5: Optimization (Naive, DP, BnB)
└── README.md               # Hướng dẫn sử dụng
Lưu ý: Vui lòng tạo thư mục data và đặt các file .pnml vào đó (hoặc để cùng cấp với file code). Chương trình sẽ tự động tìm trong data/ hoặc thư mục hiện tại.


### Hướng dẫn chạy chương trình:
Task 1: Đọc và kiểm tra file PNMLChương trình sẽ đọc file PNML, kiểm tra tính nhất quán (consistency) của mạng Petri (các node, cung, trọng số).
python Task1_Parser.py
Output: Thông tin về số lượng Places, Transitions, Arcs và Initial Marking. Cảnh báo lỗi cấu trúc nếu có.

Task 2: Tính toán tập Reachability (Tường minh)Sử dụng thuật toán duyệt đồ thị (BFS) để liệt kê tất cả các trạng thái có thể đạt được từ trạng thái ban đầu.
python Task2_Explicit.py
Output: Tổng số trạng thái tìm thấy và danh sách các trạng thái (nếu số lượng nhỏ).

Task 3: Tính toán tập Reachability (Symbolic - BDD)Sử dụng Binary Decision Diagrams (BDD) để biểu diễn không gian trạng thái một cách nhỏ gọn và trực quan hóa bằng hình ảnh.
python Task3_Symbolic.py
Output: Biểu thức logic của BDD, số lượng node BDD, bộ nhớ tiêu thụ.Kết quả: Tạo ra các file ảnh bdd_TestX.png minh họa đồ thị BDD.

Task 4: Phát hiện Deadlock (ILP + BDD)Kết hợp Integer Linear Programming (ILP) để tìm ứng viên Deadlock và kiểm tra lại bằng BDD xem ứng viên đó có thuộc tập Reachable hay không.
python Task4_Deadlock.py
Output: Thông báo CÓ hoặc KHÔNG tìm thấy Deadlock. Nếu có, in ra vector trạng thái Deadlock.

Task 5: Tối ưu hóa trên tập ReachabilityTìm trạng thái $M$ thuộc tập Reachability sao cho $c^T M$ đạt giá trị lớn nhất.
 Chương trình so sánh 3 phương pháp:Naive: 
 Duyệt toàn bộ tập trạng thái tường minh (từ Task 2).
 Dynamic Programming: Quy hoạch động trực tiếp trên các node của BDD.
 Branch & Bound: Nhánh cận trên cấu trúc BDD.Bashpython Task5_Optimize.py
Output: Giá trị tối ưu (Max value) và thời gian thực thi của cả 3 phương pháp để so sánh hiệu năng.

### Dữ liệu kiểm thử (Test Data)Chương trình mặc định chạy trên danh sách các file sau (được cấu hình trong hàm main):
Test1.pnml
Test2.pnml
Test_Spurious.pnml
Để thay đổi file input, bạn có thể chỉnh sửa biến files trong khối if __name__ == "__main__": ở cuối mỗi file code.
👥 Thành viên nhóm[Họ và tên SV 1] - [MSSV][Họ và tên SV 2] - [MSSV][Họ và tên SV 3] - [MSSV]⚠️ 

### Khắc phục sự cố thường gặp
Lỗi FileNotFoundError: [Errno 2] No such file or directory: 'dot':
Nguyên nhân: Máy chưa cài Graphviz hoặc chưa thêm vào PATH.
Khắc phục: Xem lại mục Cài đặt Graphviz ở trên.Lỗi liên quan đến cài đặt pyeda trên Windows:pyeda là thư viện C extension, đôi khi khó cài trên Windows. Nếu pip install pyeda thất bại, bạn có thể cần cài đặt Microsoft Visual C++ Build Tools trước.
Giải pháp thay thế: Sử dụng WSL (Windows Subsystem for Linux) hoặc Docker.