from utils.Parser import PetriNet



if __name__ == "__main__":
    net = PetriNet()
    try:
        if net.parsePNML('data/template.pnml'):
            print("\n--- Biểu Diễn Petri Net Nội Bộ ---")
            net.printPetriNet()
            print("\nInitial Marking Vector (theo ID Place được sắp xếp):")
            print(net.getInitialMarkingVector())
    except FileNotFoundError:
        print("Lỗi: Không tìm thấy tệp 'test.pnml'. Vui lòng kiểm tra lại đường dẫn.")
    except Exception as e:
        print(f"Lỗi xảy ra trong quá trình phân tích PNML: {e}")