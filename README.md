# Bài Tập Lớn: Symbolic and Algebraic Reasoning in Petri Nets

**Môn học:** Mô hình hóa Toán học (Mathematical Modeling) - CO2011  
**Giảng viên hướng dẫn:** ThS. Mai Xuân Toàn  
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

> [!WARNING]
> Nếu sử dụng hệ điều hành Windows, khuyến nghị sử dụng WSL để chạy các chương trình một cách mượt mà. Trong WSL, cài đặt môi trường ảo (venv), sau đó cài đặt các package và thư viện cần thiết như trên.

## Cấu trúc thư mục  

```text
.
├── data/                  
│   ├── Test1.pnml
│   ├── Task1_consistencyCheck.pnml
│   ├── Test2.pnml
│   ├── Task3_large.pnml
│   ├── Task4_spurious.pnml
│   ├── Task5_medium.pnml
│   └── Test_deep.pnml                  
│── Task1_Parser.py
│── Task2_Explicit.py
│── Task3_Symbolic.py
│── Task4_Deadlock.py
│── Task5_Optimize.py
└── README.md              
```


## Hướng dẫn chạy chương trình:  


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

  **Output**: Tổng số trạng thái tìm thấy và danh sách các trạng thái.
  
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

  **Output**: Biểu thức logic của BDD, số lượng node BDD, bộ nhớ tiêu thụ, tạo ra các file ảnh bdd_TestX.png minh họa đồ thị BDD. Sau đó so sánh hiệu năng giữa 2 phương pháp BDD (Symbolic) và BFS (Explicit).
  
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


  **Output**: Mạng Petri đang chạy có Deadlock hay không. Nếu có, in ra vector trạng thái Deadlock. Nếu có nghiệm ảo thì báo rằng hệ thống sống, không có Deadlock.
  
---

### Task 5: Tối ưu hóa trên tập Reachability  

  Tìm trạng thái $M$ thuộc tập Reachability sao cho $c^T M$ đạt giá trị lớn nhất.  
  
   Chương trình so sánh 3 phương pháp:  
   
   1. **Naive**: Duyệt toàn bộ tập trạng thái tường minh (từ Task 2).  
   3. **Branch & Bound**: Nhánh cận trên cấu trúc BDD.Bashpython Task5_Optimize.py

 - **Windows**:
 ```
python Task5_Optimize.py  
```
- **MacOS**:
 ```
python3 Task5_Optimize.py 
```
   
  **Output**: Giá trị tối ưu và thời gian thực thi của cả 2 phương pháp để so sánh hiệu năng.
  

## Dữ liệu kiểm thử   
Chương trình mặc định chạy trên danh sách các file sau (được cấu hình trong hàm main):  

- Test1.pnml  
- Task1_consistencyCheck.pnml  
- Test2.pnml
- Task3_large.pnml
- Task4_spurious.pnml
- Task5_medium.pnml
- Task5_deep.pnml

Test1.pnml và Test2.pnml là 2 test chạy chung cho cả 5 task, còn với Task1_spurious.pnml là để kiểm tra tính ổn định của 1 mạng Petri, Task3_large.pnml dùng để so sánh hiệu suất giữa BDD(Symbolic) và BFS(ExPlicit), Task4_Spurious.pnml dùng để kiểm tra trường hợp mạng có nhiều Deadlocks giả trong Task 4, Task5_medium.pnml và Task5_deep.pnml dùng để test các phương pháp trong Task 5.

## Danh sách thành viên

- **Huỳnh Minh Triết** - 2353213
- **Trần Duy Phước Nghĩa** - 2412275
- **Phan Hải Phong** - 2412650
- **Bùi Trịnh Nguyên Khải** - 2411551
- **Huỳnh Trần Hữu Nghĩa** -  2412259
