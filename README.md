# Bài Tập Lớn: Symbolic and Algebraic Reasoning in Petri Nets

**Môn học:** Mô hình hóa Toán học (Mathematical Modeling) - CO2011  
**Giảng viên hướng dẫn:** TS. Trịnh Văn Giang  
**Học kỳ:** 251 (2025 - 2026)


## Giới thiệu

Bài Tập Lớn này cài đặt các thuật toán phân tích mạng Petri (Petri Nets) 1-safe, kết hợp giữa các phương pháp duyệt không gian trạng thái tường minh (**Explicit State Space Exploration**) và phương pháp biểu tượng (**Symbolic**) sử dụng **BDD** (Binary Decision Diagrams) và **ILP** (Integer Linear Programming).

### Mục tiêu chính:
1.  **Parser:** Đọc và kiểm tra tính nhất quán của file PNML.
2.  **Explicit Reachability:** Tìm tập trạng thái đạt được bằng thuật toán BFS/DFS.
3.  **Symbolic Reachability:** Sử dụng BDD để biểu diễn không gian trạng thái lớn.
4.  **Deadlock Detection:** Phát hiện khóa chết (deadlock) dùng ILP kết hợp BDD.
5.  **Optimization:** Tìm trạng thái tối ưu hóa hàm mục tiêu tuyến tính trên tập Reachability.

## Yêu cầu  

Dự án được viết bằng **Python**. Để chạy được chương trình, cần cài đặt các thư viện sau:

### 1. Cài đặt thư viện Python
Sử dụng `pip` để cài đặt các gói cần thiết:

```bash
pip install pyeda pulp numpy
```

  - **PyEDA**: Dùng cho tính toán biểu tượng (BDD).
  -  **PuLP**: Dùng cho quy hoạch tuyến tính nguyên (ILP) để tìm Deadlock.
  -   **Numpy**: Hỗ trợ tính toán ma trận/vector trong bài toán tối ưu.  
    
### 2. Cài đặt Graphviz  

Task 3 có chức năng xuất ảnh minh họa BDD (.png). Bạn cần cài đặt Graphviz trên máy  
  1. **Windows**: https://gitlab.com/api/v4/projects/4207231/packages/generic/graphviz-releases/14.1.0/windows_10_cmake_Release_graphviz-install-14.1.0-win32.exe
  2. **MacOS**:
     ```
     sudo port install graphviz
     ```
     or
     ```
     brew install graphviz
     ```
  4. **Linux**
  - **Debian/ Ubuntu**:
     ```
     sudo apt install graphviz
     ```
   - **Fedora project, Rocky Linux, Redhat Enterprise Linux, or CentOS**:
     ```
     sudo dnf install graphviz
     ```


## Cấu trúc thư mục  

```text
.
├── data/                  
│   ├── Test1.pnml
│   ├── Test2.pnml
│   └── Test_Spurious.pnml
├── src/                   
│   ├── Task1_Parser.py
│   ├── Task2_Explicit.py
│   ├── Task3_Symbolic.py
│   ├── Task4_Deadlock.py
│   └── Task5_Optimize.py
└── README.md              
```



## Hướng dẫn chạy chương trình:  

>[!IMPORTANT]
>Cần chuyển đường dẫn đến thư mục **src** trước khi chạy chương trình.
>```
>cd src
>```  

---

### Task 1: Đọc và kiểm tra file PNML  

  Chương trình sẽ đọc file PNML, kiểm tra tính nhất quán (consistency) của mạng Petri (các node, cung, trọng số).  

  - **Windows**:
  ```
  python Task1_Parser.py
  ```
  - **MacOS**:
  ```
  python3 Task1_Parser.py
  ```

  **Output**: Thông tin về số lượng Places, Transitions, Arcs và Initial Marking. Cảnh báo lỗi cấu trúc nếu có.

---

### Task 2: Tính toán tập Reachability (Tường minh)  

  Sử dụng thuật toán duyệt đồ thị (BFS) để liệt kê tất cả các trạng thái có thể đạt được từ trạng thái ban đầu.  
  
  - **Windows**:
  ```
  python Task2_Explicit.py  
  ```
  - **MacOS**:
  ```
  python3 Task2_Expicit.py
  ```

  **Output**: Tổng số trạng thái tìm thấy và danh sách các trạng thái (nếu số lượng nhỏ).
  
---

### Task 3: Tính toán tập Reachability (Symbolic - BDD)  

  Sử dụng Binary Decision Diagrams (BDD) để biểu diễn không gian trạng thái một cách nhỏ gọn và trực quan hóa bằng hình ảnh.  
 

  - **Windows**:
  ```
  python Task3_Symbolic.py  
  ```
  - **MacOS**:
  ```
  python3 Task3_Symbolic.py  
  ```

  **Output**: Biểu thức logic của BDD, số lượng node BDD, bộ nhớ tiêu thụ, tạo ra các file ảnh bdd_TestX.png minh họa đồ thị BDD.
  
---

### Task 4: Phát hiện Deadlock (ILP + BDD)  

  Kết hợp Integer Linear Programming (ILP) để tìm ứng viên Deadlock và kiểm tra lại bằng BDD xem ứng viên đó có thuộc tập Reachable hay không.  
 

  - **Windows**:
   ```
  python Task4_Deadlock.py  
  ```
  - **MacOS**:
   ```
  python3 Task4_Deadlock.py  
  ```


  **Output**: Mạng Petri đang chạy có Deadlock hay không. Nếu có, in ra vector trạng thái Deadlock.
  
---

### Task 5: Tối ưu hóa trên tập Reachability  

  Tìm trạng thái $M$ thuộc tập Reachability sao cho $c^T M$ đạt giá trị lớn nhất.  
  
   Chương trình so sánh 3 phương pháp:  
   
   1. **Naive**: Duyệt toàn bộ tập trạng thái tường minh (từ Task 2).  
   2. **Dynamic** Programming: Quy hoạch động trực tiếp trên các node của BDD.  
   3. **Branch & Bound**: Nhánh cận trên cấu trúc BDD.Bashpython Task5_Optimize.py

 - **Windows**:
 ```
python Task5_Optimize.py  
```
- **MacOS**:
 ```
python3 Task5_Optimize.py 
```
   
  **Output**: Giá trị tối ưu (Max value) và thời gian thực thi của cả 3 phương pháp để so sánh hiệu năng.
  

## Dữ liệu kiểm thử (Test Data)  
Chương trình mặc định chạy trên danh sách các file sau (được cấu hình trong hàm main):  
- Test1.pnml  
- Test2.pnml  
- Test_Spurious.pnml  
Để thay đổi file input, bạn có thể chỉnh sửa biến files trong khối if __name__ == "__main__": ở cuối mỗi file code.  

### Khắc phục sự cố thường gặp  
Lỗi FileNotFoundError: [Errno 2] No such file or directory: 'dot':  
Nguyên nhân: Máy chưa cài Graphviz hoặc chưa thêm vào PATH.  
Khắc phục: Xem lại mục Cài đặt Graphviz ở trên.Lỗi liên quan đến cài đặt pyeda trên Windows:pyeda là thư viện C extension, đôi khi khó cài trên Windows. Nếu pip install pyeda thất bại, bạn có thể cần cài đặt Microsoft Visual C++ Build Tools trước.  
Giải pháp thay thế: Sử dụng WSL (Windows Subsystem for Linux) hoặc Docker.  
