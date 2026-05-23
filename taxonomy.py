from models import ItemRule


DEFAULT_TAXONOMY = [
    ItemRule("DUCT_STRAIGHT_RECT", "Ống gió thẳng", "RECT_LENGTH", ["ong gio thang", "ong gio", "air duct", "duct"]),
    ItemRule("DUCT_ROUND", "Ống gió tròn", "ROUND_LENGTH", ["ong gio tron", "ong tron", "round duct"], ["con", "cut", "co", "te", "chan re"]),
    ItemRule("DUCT_FLEX", "Ống gió mềm", "ROUND_LENGTH", ["ong gio mem", "ong mem", "flexible duct", "ong mem ord"]),
    ItemRule("REDUCER_RECT_RECT", "Côn vuông-vuông", "RECT_RECT_LENGTH", ["con vuong vuong", "con thu vuong", "thu vuong", "giam vuong", "chuyen tiet dien vuong"]),
    ItemRule("REDUCER_RECT_ROUND", "Côn vuông-tròn", "RECT_DIAMETER_LENGTH", ["con vuong tron", "vuong tron", "vuong-tron", "chuyen vuong sang tron", "chuyen tiet dien vuong tron"]),
    ItemRule("REDUCER_ROUND_ROUND", "Côn ống tròn", "ROUND_ROUND_LENGTH", ["con ong tron", "con tron", "thu d", "giam d"]),
    ItemRule("ELBOW_RECT", "Cút ống vuông", "ELBOW_RECT_RADIUS", ["cut", "co", "elbow", "chuyen huong", "chech", "goc"], ["tron"]),
    ItemRule("ELBOW_ROUND", "Cút ống tròn", "ELBOW_ROUND_RADIUS", ["cut tron", "co tron", "elbow round", "chech tron"]),
    ItemRule("TEE_RECT", "Tê", "RECT_RECT_LENGTH", ["te", "nga 3", "nga ba", "tee", "chac ba"]),
    ItemRule("TEE_ROUND", "Tê ống tròn", "ROUND_ROUND_LENGTH", ["te ong tron", "te tron", "tee round"]),
    ItemRule("BRANCH_RECT", "Chân rẽ vuông", "BRANCH_RECT", ["chan re", "got giay", "got giay", "co chich", "branch boot"]),
    ItemRule("BRANCH_RECT_ROUND", "Chân rẽ Vuông-Tròn", "BRANCH_RECT_ROUND", ["chan re vuong tron", "got giay vuong tron", "co chich tron"]),
    ItemRule("CAP_RECT", "Phụ kiện bịt đầu", "CAP_RECT", ["bit dau", "bit 1 dau", "dau bit", "nut bit", "phu kien bit dau"]),
    ItemRule("CAP_ROUND", "Phụ kiện bịt đầu ống tròn", "CAP_ROUND", ["bit dau ong tron", "bit dau tron"]),
    ItemRule("Z_OFFSET_RECT", "Z chuyển", "Z_OFFSET_RECT", ["z chuyen", "luon", "chuyen cao do", "z-shape"]),
    ItemRule("Z_OFFSET_ROUND", "Z chuyển tròn", "Z_OFFSET_ROUND", ["z chuyen tron", "luon tron"]),
    ItemRule("GRILLE", "Cửa gió", "FACE_RECT", ["cua gio", "mieng gio", "louver", "sag", "eag", "rag", "slot", "nan bau duc", "khuech tan"]),
    ItemRule("BOX_GRILLE", "Hộp cửa gió 5 mặt kín", "BOX_RECT_LENGTH", ["hop gio", "box gio", "hop cua gio", "hop box"]),
    ItemRule("VAN", "Van", "VAN", ["van", "vcd", "md", "nrd", "prd", "fd", "mfd", "obd"]),
    ItemRule("GENERIC", "Không xác định", "GENERIC", []),
]
