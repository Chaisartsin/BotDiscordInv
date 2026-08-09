import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const knowledgeDir = path.join(projectRoot, "data", "knowledge");
const outputDir = path.join(projectRoot, "outputs", "rag_knowledge_v2");
const previewDir = path.join(outputDir, "previews");
const reviewedOn = "2026-07-30";
const knowledgeVersion = "1.0";

const columns = [
  "id",
  "category",
  "level",
  "title",
  "text",
  "key_points",
  "common_mistake",
  "example",
  "questions",
  "tags",
  "source_name",
  "source_url",
  "reviewed_on",
  "language",
  "approved_for_rag",
  "version",
];

const sources = {
  setMarket: [
    "SET — ภาพรวมข้อมูลการซื้อขาย",
    "https://www.set.or.th/th/market",
  ],
  setTri: [
    "SET — ข้อมูลดัชนีผลตอบแทนรวม (TRI)",
    "https://www.set.or.th/th/market/index/tri/profile",
  ],
  setStock: [
    "SET — สรุปภาพรวมตลาดหุ้น",
    "https://www.set.or.th/th/market/product/stock",
  ],
  setStats: [
    "SET — คู่มือสูตรค่าสถิติตลาดหลักทรัพย์",
    "https://media.set.or.th/set/Documents/2022/Mar/SET_Formula_Glossary.pdf",
  ],
  setOrders: [
    "SET — ประเภทคำสั่งซื้อขาย",
    "https://www.set.or.th/th/market/information/trading-procedure/order-types",
  ],
  setEtf: [
    "SET — ข้อมูลลักษณะผลิตภัณฑ์ ETF",
    "https://www.set.or.th/th/market/product/etf/introduction",
  ],
  setLeveragedEtf: [
    "SET — Leveraged & Inverse ETF",
    "https://www.set.or.th/th/market/product/etf/leveraged-and-inverse-etf",
  ],
  setDr: [
    "SET — ข้อมูลลักษณะผลิตภัณฑ์ DR",
    "https://www.set.or.th/th/market/product/dr/introduction",
  ],
  setReit: [
    "SET — การจดทะเบียน REIT",
    "https://www.set.or.th/th/listing/equities/reits",
  ],
  setDca: [
    "SET InvestNow — DCA กับหุ้น",
    "https://www.setinvestnow.com/th/knowledge/article/91-tsi-investing-in-stocks-with-dca-strategy",
  ],
  secRole: [
    "สำนักงาน ก.ล.ต. — ก.ล.ต. กับผู้ลงทุน",
    "https://www.sec.or.th/TH/pages/investors/secandinvestors.aspx",
  ],
  secCheck: [
    "สำนักงาน ก.ล.ต. — ระวังถูกหลอกให้ลงทุน",
    "https://www.sec.or.th/TH/pages/investors/investors1.aspx",
  ],
  secCheckUpdate: [
    "สำนักงาน ก.ล.ต. — SEC Check First และ Investor Alert",
    "https://www.sec.or.th/TH/Pages/News_Detail.aspx?SECID=12509",
  ],
  secScam: [
    "สำนักงาน ก.ล.ต. — สัญญาณเตือนภัยหลอกลงทุน",
    "https://www.sec.or.th/th/Pages/News_Detail.aspx?Lang=10716&NewsNo=10716&NewsYear=10716&SECID=10716",
  ],
  secInvestmentInfo: [
    "สำนักงาน ก.ล.ต. — ข้อมูลเกี่ยวกับการลงทุน",
    "https://www.sec.or.th/TH/Pages/Investors/investment-info.aspx",
  ],
  secKnowledge: [
    "สำนักงาน ก.ล.ต. — รู้จักผลิตภัณฑ์และบริการลงทุน",
    "https://www.sec.or.th/TH/Pages/Investors/KnowledgeforInvestment.aspx",
  ],
  secFund: [
    "สำนักงาน ก.ล.ต. — รู้จักกองทุนรวม",
    "https://www.sec.or.th/TH/pages/investors/mutualfundproduct.aspx",
  ],
  secFundInfo: [
    "สำนักงาน ก.ล.ต. — เข้าใจข้อมูลกองทุน",
    "https://insight-fund.sec.or.th/mutual-fund-info/understand-fund-info",
  ],
  secFees: [
    "สำนักงาน ก.ล.ต. — ค่าธรรมเนียมกองทุนรวม",
    "https://www.sec.or.th/TH/Pages/LawandRegulations/Fees.aspx",
  ],
  secRights: [
    "สำนักงาน ก.ล.ต. — สิทธิของผู้ถือหน่วยลงทุน",
    "https://www.sec.or.th/TH/Pages/Investors/RightUnitHolder.aspx",
  ],
  secDigital: [
    "สำนักงาน ก.ล.ต. — ผู้ประกอบธุรกิจสินทรัพย์ดิจิทัล",
    "https://www.sec.or.th/TH/Pages/LawandRegulations/DigitalAssetBusiness.aspx",
  ],
  secDigitalGuide: [
    "สำนักงาน ก.ล.ต. — คู่มือการลงทุนสินทรัพย์ดิจิทัล",
    "https://sec.or.th/TH/Documents/DigitalAsset/DigitalAssetInvestment-Guide.pdf",
  ],
};

function entry(
  id,
  category,
  title,
  text,
  keyPoints,
  commonMistake,
  example,
  questions,
  tags,
  sourceKey,
  level = "beginner",
) {
  const [sourceName, sourceUrl] = sources[sourceKey];
  return {
    id,
    category,
    level,
    title,
    text,
    key_points: keyPoints,
    common_mistake: commonMistake,
    example,
    questions,
    tags,
    source_name: sourceName,
    source_url: sourceUrl,
    reviewed_on: reviewedOn,
    language: "th",
    approved_for_rag: "yes",
    version: knowledgeVersion,
  };
}

const setKnowledge = [
  entry(
    "SET001",
    "thai_set",
    "หุ้นในตลาดหลักทรัพย์คือส่วนความเป็นเจ้าของบริษัท",
    "หุ้นสามัญที่ซื้อขายในตลาดหลักทรัพย์เป็นหลักทรัพย์ที่บริษัทมหาชนใช้ระดมทุน ผู้ถือหุ้นมีส่วนในความเป็นเจ้าของและอาจได้ผลตอบแทนจากราคาหรือเงินปันผล แต่บริษัทไม่รับประกันว่าราคาจะขึ้นหรือจ่ายปันผลทุกงวด",
    "ผู้ถือหุ้นเป็นเจ้าของตามสิทธิของหุ้น; ราคาขึ้นลงตามข้อมูลและอุปสงค์อุปทาน; เงินปันผลขึ้นกับผลประกอบการและมติที่เกี่ยวข้อง",
    "คิดว่าหุ้นใน SET ปลอดภัยเหมือนเงินฝากเพียงเพราะบริษัทจดทะเบียนแล้ว",
    "ซื้อหุ้นบริษัทหนึ่ง 100 หุ้นทำให้มีสิทธิทางเศรษฐกิจตามจำนวนหุ้น แต่ไม่ได้รับประกันเงินต้นหรือกำไร",
    "หุ้นในตลาดหลักทรัพย์คืออะไร|ซื้อหุ้นแล้วเป็นเจ้าของบริษัทไหม|หุ้น SET รับประกันเงินต้นหรือไม่",
    "SET,หุ้นไทย,หุ้นสามัญ,ownership,dividend",
    "setMarket",
  ),
  entry(
    "SET002",
    "thai_set",
    "SET Index กับดัชนีผลตอบแทนรวม TRI ต่างกันอย่างไร",
    "ดัชนีราคามักสะท้อนการเปลี่ยนแปลงราคาของหลักทรัพย์ ส่วนดัชนีผลตอบแทนรวม หรือ TRI นับทั้งกำไรขาดทุนจากราคา สิทธิในการจองซื้อหุ้น และเงินปันผลโดยสมมติว่านำกลับไปลงทุน จึงเหมาะกว่าสำหรับมองผลตอบแทนรวมระยะยาว",
    "ดัชนีราคาไม่รวมกระแสเงินสดทุกประเภท; TRI รวมปันผลและสิทธิบางอย่าง; เลือกเกณฑ์เปรียบเทียบให้ตรงกับผลตอบแทนที่ต้องการวัด",
    "เทียบผลตอบแทนพอร์ตที่รวมเงินปันผลกับ SET Index แบบราคาแล้วสรุปว่าพอร์ตชนะตลาด",
    "หากราคาหุ้นไม่เปลี่ยนแต่มีเงินปันผล TRI อาจเพิ่มขึ้นแม้ดัชนีราคาจะทรงตัว",
    "SET Index ต่างจาก SET TRI อย่างไร|TRI รวมเงินปันผลไหม|ควรใช้ดัชนีอะไรเทียบพอร์ต",
    "SET Index,SET TRI,total return index,ดัชนีผลตอบแทนรวม,benchmark",
    "setTri",
  ),
  entry(
    "SET003",
    "thai_set",
    "อ่าน Market Cap P/E P/BV และ Dividend Yield อย่างระมัดระวัง",
    "หน้าภาพรวมตลาดของ SET แสดงมูลค่าหลักทรัพย์ตามราคาตลาดและอัตราส่วน เช่น P/E P/BV และอัตราเงินปันผลตอบแทน ตัวเลขเหล่านี้เป็นจุดเริ่มเปรียบเทียบ ไม่ใช่คำตัดสินว่าหุ้นถูก แพง ดี หรือปลอดภัยโดยลำพัง",
    "Market cap คือราคาเทียบจำนวนหุ้น; P/E ต้องดูคุณภาพและความยั่งยืนของกำไร; Dividend yield สูงอาจเกิดจากราคาที่ลดลง",
    "ซื้อหุ้นเพราะ P/E ต่ำหรือ dividend yield สูงโดยไม่ตรวจหนี้ กระแสเงินสด และเหตุการณ์พิเศษ",
    "หุ้น P/E ต่ำอาจสะท้อนว่าตลาดคาดว่ากำไรจะลด จึงต้องอ่านข้อมูลบริษัทเพิ่มเติม",
    "market cap คืออะไร|P/E ต่ำแปลว่าหุ้นถูกเสมอไหม|dividend yield สูงดีเสมอหรือไม่",
    "market cap,P/E,P/BV,dividend yield,valuation,SET",
    "setStock",
  ),
  entry(
    "SET004",
    "thai_set",
    "ปริมาณซื้อขาย มูลค่าซื้อขาย และสภาพคล่อง",
    "SET รายงานปริมาณและมูลค่าซื้อขายเพื่อช่วยให้เห็นกิจกรรมของตลาด สภาพคล่องหมายถึงความสามารถในการซื้อหรือขายโดยไม่ทำให้ราคาเปลี่ยนมากเกินไป จึงควรดูทั้งปริมาณ ส่วนต่างราคาเสนอซื้อขาย และขนาดคำสั่งที่ต้องการ",
    "ปริมาณสูงไม่เท่ากับราคาจะขึ้น; หุ้นสภาพคล่องต่ำอาจมี bid-ask spread กว้าง; คำสั่งใหญ่มีโอกาสได้หลายราคา",
    "เห็นวอลุ่มเพิ่มแล้วซื้อทันทีโดยไม่ดูว่าราคาเกิดจากแรงซื้อหรือแรงขายและไม่ตรวจสเปรด",
    "หุ้นมีข้อเสนอซื้อ 10.00 บาทและข้อเสนอขาย 10.20 บาท ผู้ซื้อทันทีเริ่มต้นด้วยต้นทุนจากสเปรดประมาณ 0.20 บาทต่อหุ้น",
    "volume บอกอะไร|มูลค่าซื้อขายต่างจากปริมาณอย่างไร|หุ้นสภาพคล่องต่ำเสี่ยงอะไร",
    "SET,volume,trading value,liquidity,bid ask spread,สภาพคล่อง",
    "setStats",
  ),
  entry(
    "SET005",
    "thai_set",
    "Limit Order ต่างจาก Market Order",
    "Limit Order ระบุราคาสูงสุดที่ยอมซื้อหรือราคาต่ำสุดที่ยอมขาย จึงควบคุมราคาได้แต่ไม่รับประกันว่าจะจับคู่ ส่วน Market Order ต้องการซื้อหรือขายทันทีที่ราคาดีที่สุดและอาจจับคู่หลายระดับราคา ทำให้ราคาจริงต่างจากราคาที่เห็นได้",
    "Limit คุมราคาแต่ไม่คุมการได้ซื้อขาย; Market เน้นความเร็วแต่มีความเสี่ยงด้านราคา; สภาพคล่องมีผลต่อ slippage",
    "ใช้ Market Order กับหลักทรัพย์สภาพคล่องต่ำแล้วคาดว่าจะได้ทั้งจำนวนที่ราคาหน้าจอเดียว",
    "หาก offer มีของน้อยที่ 10.00 บาท ส่วนที่เหลือของ Market Order อาจจับคู่ที่ 10.10 หรือสูงกว่า",
    "limit order ต่างจาก market order อย่างไร|ทำไมคำสั่งไม่จับคู่|slippage คืออะไร",
    "SET,limit order,market order,slippage,ประเภทคำสั่ง",
    "setOrders",
  ),
  entry(
    "SET006",
    "thai_set",
    "ATO ATC FAK และ FOK คือคำสั่งมีเงื่อนไข",
    "ATO ใช้ซื้อขายที่ราคาเปิดและ ATC ใช้ที่ราคาปิดโดยส่งในช่วงที่กำหนด ส่วน FAK จะจับคู่ทันทีเท่าที่ทำได้แล้วตัดส่วนที่เหลือ และ FOK ต้องจับคู่ครบทั้งจำนวนทันทีไม่เช่นนั้นคำสั่งทั้งหมดจะถูกยกเลิก",
    "ATO และ ATC ไม่ได้ระบุราคาตายตัวล่วงหน้า; FAK ยอมให้ได้บางส่วน; FOK ต้องครบทั้งจำนวน",
    "ส่ง ATC เพราะคิดว่ารู้ราคาปิดแน่นอน ทั้งที่ราคาปิดเกิดจากกระบวนการคำนวณและคำสั่งในตลาด",
    "คำสั่งซื้อ FOK 1,000 หุ้นจะยกเลิกทั้งหมดหากจับคู่ทันทีได้เพียง 900 หุ้น",
    "ATO คืออะไร|ATC คืออะไร|FAK ต่างจาก FOK อย่างไร",
    "SET,ATO,ATC,FAK,FOK,order condition",
    "setOrders",
  ),
  entry(
    "SET007",
    "thai_set",
    "เครื่องหมาย XD XR และ XW บอกว่าราคาไม่รวมสิทธิ",
    "ในวันขึ้นเครื่องหมาย X ราคาซื้อขายของหลักทรัพย์ไม่รวมสิทธิประโยชน์บางประเภทแล้ว เช่น XD สำหรับเงินปันผล XR สำหรับสิทธิจองซื้อหุ้นเพิ่มทุน และ XW สำหรับสิทธิรับใบสำคัญแสดงสิทธิ ผู้ซื้อในวันนั้นจึงไม่ได้สิทธิตามรอบดังกล่าว",
    "ตรวจวันขึ้นเครื่องหมายก่อนซื้อ; ราคามักปรับตามมูลค่าสิทธิ; เครื่องหมาย X ไม่ได้แปลว่าบริษัทผิดปกติเสมอไป",
    "เห็นราคาลดในวัน XD แล้วสรุปว่าธุรกิจแย่ลงโดยไม่คำนึงถึงมูลค่าเงินปันผลที่ถูกตัดออก",
    "ผู้ซื้อหุ้นในวัน XD จะไม่ได้รับเงินปันผลของรอบที่กำหนด แม้จะถือหุ้นหลังจากซื้อทันที",
    "XD คืออะไร|XR คืออะไร|ซื้อหุ้นวัน XD ได้ปันผลไหม|ทำไมราคาลดหลังขึ้น XD",
    "SET,XD,XR,XW,corporate action,เงินปันผล,สิทธิ",
    "setOrders",
  ),
  entry(
    "SET008",
    "thai_set",
    "ETF ในตลาดไทยคือกองทุนที่ซื้อขายคล้ายหุ้น",
    "ETF เป็นกองทุนเปิดที่จดทะเบียนซื้อขายในตลาดหลักทรัพย์ ราคาซื้อขายเปลี่ยนระหว่างวันและกองทุนมักติดตามตะกร้าสินทรัพย์หรือดัชนี ผู้ลงทุนจึงเข้าถึงสินทรัพย์หลายรายการผ่านหน่วยเดียวได้ แต่ยังมีความเสี่ยงตามสินทรัพย์อ้างอิง",
    "ETF ซื้อขายผ่านบัญชีหลักทรัพย์; การกระจายขึ้นกับสิ่งที่กองถือ; ผลตอบแทนอาจต่างจากดัชนีเพราะค่าธรรมเนียมและ tracking error",
    "คิดว่า ETF ทุกกองกระจายทั่วโลก ทั้งที่บางกองถือเพียงอุตสาหกรรมหรือธีมเดียว",
    "ETF ที่ติดตามหุ้นกลุ่มพลังงานช่วยกระจายในหลายบริษัทแต่ยังมีความเสี่ยงกระจุกในอุตสาหกรรมเดียว",
    "ETF ใน SET คืออะไร|ETF ต่างจากกองทุนรวมทั่วไปอย่างไร|ETF กระจายความเสี่ยงเสมอไหม",
    "SET,ETF,exchange traded fund,ดัชนี,tracking error,diversification",
    "setEtf",
  ),
  entry(
    "SET009",
    "thai_set",
    "ราคา ETF ต้องเทียบกับ NAV และ iNAV",
    "ราคาซื้อขาย ETF เกิดจาก bid และ offer ในตลาด ขณะที่ NAV คือมูลค่าทรัพย์สินสุทธิต่อหน่วยจากข้อมูลสิ้นวัน และ iNAV เป็นค่าประมาณระหว่างวัน ราคาอาจสูงหรือต่ำกว่ามูลค่าเหล่านี้จากอุปสงค์ อัตราแลกเปลี่ยน หรือสภาพคล่อง",
    "ดูทั้งราคา iNAV และ spread; market maker ช่วยเสนอราคาแต่ไม่กำจัดความเสี่ยง; premium และ discount เปลี่ยนได้",
    "ซื้อ ETF เพราะราคาเป็นตัวเลขต่ำโดยไม่เทียบกับมูลค่าทรัพย์สินต่อหน่วยหรือสินทรัพย์อ้างอิง",
    "ETF ราคา 10.20 บาทเมื่อ iNAV 10.00 บาทซื้อขายที่ premium โดยประมาณ 2% ก่อนคิดต้นทุนอื่น",
    "NAV ต่างจาก iNAV อย่างไร|ETF premium discount คืออะไร|market maker ทำอะไร",
    "SET,ETF,NAV,iNAV,premium,discount,market maker",
    "setEtf",
  ),
  entry(
    "SET010",
    "thai_set",
    "Leveraged และ Inverse ETF เน้นเป้าหมายรายวัน",
    "Leveraged ETF พยายามขยายผลตอบแทนรายวันของดัชนี ส่วน Inverse ETF พยายามให้ผลตอบแทนรายวันในทิศทางตรงข้าม การปรับสมดุลรายวันและผลทบต้นทำให้ผลลัพธ์หลายวันอาจไม่เท่ากับตัวคูณง่าย ๆ ของดัชนี",
    "เป้าหมายเป็นรายวัน; ความผันผวนและ compounding ทำให้ผลระยะยาวเบี่ยงเบน; ความเสี่ยงสูงกว่า ETF ปกติ",
    "ถือ leveraged ETF หลายเดือนแล้วคาดว่าผลตอบแทนจะเท่ากับสองเท่าของดัชนีตลอดช่วง",
    "ดัชนีขึ้น 10% แล้วลง 10% ไม่กลับจุดเดิม และ ETF ที่คูณรายวันอาจเบี่ยงมากขึ้นจากเส้นทางราคา",
    "leveraged ETF ทำงานอย่างไร|inverse ETF ถือยาวได้ไหม|ทำไมผลตอบแทนไม่เท่าตัวคูณ",
    "SET,leveraged ETF,inverse ETF,daily reset,compounding,path dependency",
    "setLeveragedEtf",
    "intermediate",
  ),
  entry(
    "SET011",
    "thai_set",
    "DR ช่วยซื้อสิทธิในหลักทรัพย์ต่างประเทศผ่านตลาดไทย",
    "DR หรือตราสารแสดงสิทธิในหลักทรัพย์ต่างประเทศซื้อขายบนตลาดหลักทรัพย์ไทยและชำระเป็นเงินบาท มูลค่าอ้างอิงหลักทรัพย์ต่างประเทศตามอัตราส่วนที่ผู้ออกกำหนด ผู้ลงทุนจึงต้องเข้าใจทั้งหลักทรัพย์อ้างอิงและเงื่อนไขของ DR",
    "DR ไม่ใช่หุ้นไทยของบริษัทอ้างอิงโดยตรง; ตรวจอัตราแปลงและผู้ออก; ราคาเชื่อมกับหลักทรัพย์ต่างประเทศและอัตราแลกเปลี่ยน",
    "เห็นชื่อบริษัทต่างประเทศบนสัญลักษณ์แล้วคิดว่าหนึ่ง DR เท่ากับหนึ่งหุ้นต่างประเทศเสมอ",
    "หากอัตราส่วนกำหนด 100 DR ต่อหนึ่งหลักทรัพย์อ้างอิง จำนวนหน่วยและราคาต่อหน่วยต้องอ่านตามอัตรานั้น",
    "DR คืออะไร|DR ต่างจากหุ้นต่างประเทศอย่างไร|ซื้อ DR ใช้เงินบาทไหม",
    "SET,DR,depositary receipt,หลักทรัพย์ต่างประเทศ,อัตราแปลง,เงินบาท",
    "setDr",
  ),
  entry(
    "SET012",
    "thai_set",
    "DR มีความเสี่ยงจากตลาดต่างประเทศ เวลา และค่าเงิน",
    "ราคาของ DR อาจได้รับผลจากราคาหลักทรัพย์อ้างอิง อัตราแลกเปลี่ยน สภาพคล่อง และเวลาซื้อขายที่ตลาดไทยกับตลาดต่างประเทศไม่ตรงกัน เมื่อแหล่งอ้างอิงปิด ราคาฝั่งไทยอาจอาศัยความคาดหวังและปรับแรงเมื่อข้อมูลใหม่เข้ามา",
    "ตรวจเวลาตลาดอ้างอิง; ค่าเงินบาทมีผลต่อมูลค่า; bid-ask spread อาจกว้างเมื่อข้อมูลราคาต้นทางไม่พร้อม",
    "ซื้อ DR ขณะตลาดต่างประเทศปิดแล้วคิดว่าราคาไทยสะท้อนราคาล่าสุดอย่างสมบูรณ์และไม่มีความเสี่ยงเพิ่ม",
    "หุ้นอ้างอิงไม่เปลี่ยนในสกุลเดิม แต่เงินบาทแข็งขึ้น มูลค่า DR ในเงินบาทอาจลดลงได้",
    "DR เสี่ยงค่าเงินไหม|ทำไม DR เคลื่อนไหวตอนตลาดต่างประเทศปิด|DR มี market maker ไหม",
    "SET,DR,currency risk,market hours,liquidity,foreign underlying",
    "setDr",
    "intermediate",
  ),
  entry(
    "SET013",
    "thai_set",
    "REIT ลงทุนในอสังหาริมทรัพย์ที่สร้างรายได้",
    "REIT ระดมเงินจากผู้ลงทุนไปถือกรรมสิทธิ์หรือสิทธิการเช่าในอสังหาริมทรัพย์ที่สร้างรายได้ เช่น ค่าเช่า แล้วอาจนำรายได้มาจ่ายประโยชน์ตอบแทน ผู้ลงทุนยังเผชิญความเสี่ยงจากผู้เช่า อัตราการเข้าพัก หนี้ ดอกเบี้ย และมูลค่าทรัพย์สิน",
    "รายได้หลักมักเชื่อมกับค่าเช่า; freehold ต่างจาก leasehold; ปันผลและราคาหน่วยไม่รับประกัน",
    "เลือก REIT จากอัตราผลตอบแทนสูงสุดโดยไม่ดูอายุสิทธิการเช่า คุณภาพผู้เช่า และภาระหนี้",
    "REIT ศูนย์การค้าที่มีพื้นที่ว่างเพิ่มอาจมีรายได้ลด แม้อาคารยังมีมูลค่าและซื้อขายได้",
    "REIT คืออะไร|freehold ต่างจาก leasehold อย่างไร|REIT เสี่ยงอะไร",
    "SET,REIT,อสังหาริมทรัพย์,ค่าเช่า,freehold,leasehold",
    "setReit",
  ),
  entry(
    "SET014",
    "thai_set",
    "DCA ในหุ้นช่วยสร้างวินัยแต่ไม่แก้ปัญหาหุ้นคุณภาพต่ำ",
    "DCA คือการลงทุนเป็นงวดด้วยจำนวนเงินที่กำหนดล่วงหน้า ช่วยลดการตัดสินใจตามอารมณ์และกระจายจังหวะซื้อ แต่ผลตอบแทนยังขึ้นกับคุณภาพธุรกิจ ราคาที่จ่าย ค่าธรรมเนียม และระยะเวลาที่ถือ จึงไม่รับประกันกำไร",
    "กำหนดจำนวนและรอบลงทุน; ทบทวนพื้นฐานบริษัท; กระจายหลายธุรกิจแทนทุ่มหุ้นเดียว",
    "ทำ DCA หุ้นที่พื้นฐานเสื่อมต่อเนื่องเพราะคิดว่าซื้อถูกลงทุกเดือนย่อมกลับมากำไร",
    "ลงทุน 2,000 บาททุกเดือนอาจซื้อได้จำนวนหุ้นมากขึ้นเมื่อราคาลด แต่ขาดทุนได้หากธุรกิจถดถอยถาวร",
    "DCA หุ้นไทยคืออะไร|DCA รับประกันกำไรไหม|ควรเลือกหุ้น DCA อย่างไร",
    "SET,DCA,dollar cost averaging,หุ้นไทย,วินัย,ลงทุนสม่ำเสมอ",
    "setDca",
  ),
  entry(
    "SET015",
    "thai_set",
    "กระจายพอร์ตไทยด้วยสินทรัพย์ที่มีปัจจัยขับเคลื่อนต่างกัน",
    "การถือหลายชื่อไม่ได้แปลว่ากระจายความเสี่ยงหากทุกตัวอยู่ธุรกิจเดียวกัน ผู้เริ่มต้นอาจพิจารณาการกระจายระหว่างอุตสาหกรรมและผลิตภัณฑ์ เช่น หุ้น ETF DR หรือ REIT โดยต้องเข้าใจความเสี่ยงของแต่ละชนิดก่อน",
    "วัดน้ำหนักไม่ใช่แค่นับจำนวน; กระจายทั้งธุรกิจและแหล่งรายได้; ETF หรือ DR บางตัวก็ยังกระจุกตัว",
    "ถือหุ้นธนาคารไทยห้าตัวแล้วคิดว่าพอร์ตกระจายดีเพราะมีห้าสัญลักษณ์",
    "พอร์ตที่กระจายหลายอุตสาหกรรมและมีสินทรัพย์ต่างประเทศบางส่วนอาจตอบสนองต่อเหตุการณ์ไม่เหมือนกัน",
    "กระจายพอร์ตหุ้นไทยอย่างไร|ถือหุ้นหลายตัวเท่ากับกระจายไหม|ETF DR REIT ช่วยกระจายอย่างไร",
    "SET,diversification,asset allocation,ETF,DR,REIT,กระจายความเสี่ยง",
    "setMarket",
  ),
];

const secKnowledge = [
  entry(
    "SEC001",
    "thai_sec",
    "บทบาทของ ก.ล.ต. ไม่ใช่การป้องกันผู้ลงทุนขาดทุนทุกครั้ง",
    "สำนักงาน ก.ล.ต. กำกับดูแลผู้ประกอบธุรกิจและสนับสนุนการเปิดเผยข้อมูล การปฏิบัติอย่างเป็นธรรม และความรู้ผู้ลงทุน แต่ไม่สามารถรับประกันราคาหรือป้องกันผลขาดทุนจากการตัดสินใจลงทุนทุกกรณี ผู้ลงทุนยังต้องศึกษาข้อมูลและจัดการความเสี่ยงเอง",
    "การกำกับดูแลไม่เท่ากับรับประกันกำไร; ผู้ลงทุนมีสิทธิรับข้อมูล; ความรู้และการตรวจสอบเป็นส่วนสำคัญของการคุ้มครองตนเอง",
    "คิดว่าผลิตภัณฑ์ที่อยู่ภายใต้การกำกับของ ก.ล.ต. จะไม่ขาดทุนหรือได้รับเงินคืนแน่นอน",
    "กองทุนที่ขายโดยผู้ได้รับใบอนุญาตยังขาดทุนได้หากสินทรัพย์ที่กองทุนถือมีมูลค่าลดลง",
    "ก.ล.ต. ทำหน้าที่อะไร|ผลิตภัณฑ์ที่ ก.ล.ต. กำกับรับประกันเงินต้นไหม|ใครรับผิดชอบการตัดสินใจลงทุน",
    "Thai SEC,ก.ล.ต.,investor protection,regulation,ความเสี่ยง",
    "secRole",
  ),
  entry(
    "SEC002",
    "thai_sec",
    "ตรวจผู้ให้บริการด้วย SEC Check First ก่อนโอนเงิน",
    "SEC Check First ใช้ค้นหาบุคคล บริษัท และผลิตภัณฑ์ด้านหลักทรัพย์หรือสินทรัพย์ดิจิทัลที่ได้รับอนุญาตหรือขึ้นทะเบียน ผู้ลงทุนควรตรวจชื่อและประเภทใบอนุญาตให้ตรงกับบริการจริงก่อนเปิดบัญชี ให้ข้อมูลส่วนตัว หรือโอนเงิน",
    "ตรวจชื่อทางกฎหมายไม่ใช่แค่ชื่อเพจ; ใบอนุญาตต้องตรงประเภทบริการ; ใช้ช่องทางติดต่อจากแหล่งทางการ",
    "เชื่อรูปใบอนุญาตที่คนชักชวนส่งมาโดยไม่ค้นชื่อในระบบของ ก.ล.ต. และไม่ตรวจบัญชีรับเงิน",
    "ผู้แอบอ้างอาจใช้ชื่อคล้ายบริษัทจริง แต่ให้โอนเข้าบัญชีบุคคลอื่น จึงต้องตรวจทั้งชื่อ เว็บไซต์ และช่องทางชำระเงิน",
    "SEC Check First คืออะไร|เช็กใบอนุญาตโบรกเกอร์ไทยอย่างไร|ควรตรวจอะไรก่อนโอนเงินลงทุน",
    "Thai SEC,SEC Check First,license,licensed provider,ตรวจใบอนุญาต",
    "secCheckUpdate",
  ),
  entry(
    "SEC003",
    "thai_sec",
    "Investor Alert ช่วยตรวจรายชื่อที่อาจทำให้เข้าใจผิด",
    "Investor Alert รวบรวมรายชื่อบุคคลหรือผู้ให้บริการที่อาจถูกเข้าใจว่าอยู่ภายใต้การกำกับของ ก.ล.ต. การพบชื่อในรายการเป็นสัญญาณให้หยุดตรวจสอบเพิ่มเติม และการไม่พบชื่อก็ไม่ใช่หลักฐานว่าข้อเสนอปลอดภัยหรือได้รับอนุญาต",
    "ใช้คู่กับ SEC Check First; ตรวจข้อมูลล่าสุด; ไม่พบใน Alert ไม่เท่ากับได้รับใบอนุญาต",
    "ค้น Investor Alert แล้วไม่พบชื่อจึงรีบลงทุน ทั้งที่ยังไม่ได้ยืนยันว่าอยู่ในรายชื่อผู้ได้รับอนุญาต",
    "การตรวจสองขั้นคือค้นผู้ได้รับอนุญาตและตรวจ Investor Alert ก่อนติดต่อผ่านช่องทางทางการ",
    "Investor Alert คืออะไร|ไม่พบชื่อใน Investor Alert แปลว่าปลอดภัยไหม|ตรวจมิจฉาชีพลงทุนอย่างไร",
    "Thai SEC,Investor Alert,investment scam,warning list,SEC Check First",
    "secCheckUpdate",
  ),
  entry(
    "SEC004",
    "thai_sec",
    "สัญญาณเตือนของการหลอกลงทุน",
    "ข้อเสนอที่อ้างผลตอบแทนสูงเกินจริง รับประกันกำไร เร่งให้ตัดสินใจ บอกว่าไม่ต้องมีความรู้ ให้โอนเข้าบัญชีบุคคลธรรมดา หรือแอบอ้างคนดังและหน่วยงาน เป็นสัญญาณให้หยุดและตรวจสอบกับแหล่งทางการก่อนเสมอ",
    "ผลตอบแทนสูงมาพร้อมความเสี่ยง; ความเร่งด่วนเป็นกลวิธี; ห้ามโอนเพราะแรงกดดันหรือหลักฐานจากแชตเพียงอย่างเดียว",
    "กลัวพลาดโบนัสภายในวันนี้จึงโอนเงินก่อนตรวจผู้รับและภายหลังถูกขอให้เติมเงินเพื่อถอนกำไร",
    "หากมีคำว่าได้กำไรแน่นอนและต้องโอนภายในหนึ่งชั่วโมง ให้หยุด บันทึกหลักฐาน และตรวจ SEC Check First",
    "สัญญาณหลอกลงทุนมีอะไรบ้าง|รับประกันผลตอบแทนเชื่อได้ไหม|ทำไมไม่ควรโอนเข้าบัญชีบุคคล",
    "Thai SEC,investment scam,guaranteed return,red flags,หลอกลงทุน",
    "secScam",
  ),
  entry(
    "SEC005",
    "thai_sec",
    "เก็บหลักฐานและติดต่อ SEC Complaint Center เมื่อสงสัย",
    "เมื่อสงสัยว่าถูกชักชวนลงทุนผิดปกติ ควรหยุดโอนเงิน เก็บชื่อบัญชี ลิงก์ ข้อความ ภาพหน้าจอ และหลักฐานธุรกรรม แล้วติดต่อ SEC Complaint Center หมายเลข 1207 หรือช่องทางทางการเพื่อสอบถาม แจ้งเบาะแส และรับคำแนะนำขั้นต่อไป",
    "หยุดความเสียหายก่อน; เก็บหลักฐานให้ครบ; ติดต่อผ่านเว็บไซต์หรือหมายเลขที่ตรวจจาก ก.ล.ต. เอง",
    "โอนเพิ่มเพื่อหวังถอนเงินก้อนเดิมคืน หรือคุยต่อจนข้อความและหลักฐานสำคัญถูกลบ",
    "บันทึก URL โปรไฟล์ เลขบัญชี เวลาโอน และบทสนทนาก่อนรายงาน ช่วยให้ตรวจสอบเหตุการณ์ได้ชัดขึ้น",
    "ถูกหลอกลงทุนควรทำอย่างไร|SEC Complaint Center เบอร์อะไร|ควรเก็บหลักฐานอะไร",
    "Thai SEC,SEC Complaint Center,1207,scam report,แจ้งเบาะแส",
    "secCheck",
  ),
  entry(
    "SEC006",
    "thai_sec",
    "Suitability Test ช่วยจับคู่ผลิตภัณฑ์กับผู้ลงทุน",
    "แบบประเมินความเหมาะสมช่วยรวบรวมข้อมูลเกี่ยวกับเป้าหมาย ระยะเวลาลงทุน ฐานะการเงิน ประสบการณ์ และความสามารถรับความผันผวน เพื่อใช้ประกอบการเสนอผลิตภัณฑ์ ผลคะแนนไม่ใช่คำสั่งซื้อและควรทำใหม่เมื่อสถานการณ์ของผู้ลงทุนเปลี่ยน",
    "ตอบตามความจริง; แยกความเต็มใจเสี่ยงจากความสามารถรับความเสียหาย; ทบทวนเมื่อรายได้ เป้าหมาย หรือภาระเปลี่ยน",
    "เลือกรับความเสี่ยงสูงสุดในแบบประเมินเพื่อปลดล็อกผลิตภัณฑ์ โดยไม่เข้าใจโอกาสขาดทุน",
    "ผู้ลงทุนที่ต้องใช้เงินในหนึ่งปีอาจรับความผันผวนได้น้อยกว่าคนที่ลงทุนเพื่อเกษียณอีกหลายสิบปี",
    "suitability test คืออะไร|ทำไมต้องประเมินความเสี่ยงก่อนลงทุน|คะแนนสูงแปลว่าควรซื้อสินทรัพย์เสี่ยงไหม",
    "Thai SEC,suitability test,risk profile,time horizon,แบบประเมินความเหมาะสม",
    "secKnowledge",
  ),
  entry(
    "SEC007",
    "thai_sec",
    "กองทุนรวมใช้ผู้จัดการกองทุนแต่ยังมีความเสี่ยง",
    "กองทุนรวมรวบรวมเงินจากผู้ลงทุนและให้บริษัทจัดการที่ได้รับอนุญาตบริหารตามนโยบาย ผู้เริ่มต้นเข้าถึงพอร์ตที่หลากหลายได้ง่ายขึ้น แต่ผลตอบแทน ค่าธรรมเนียม สภาพคล่อง และความเสี่ยงแตกต่างกันตามประเภทกองทุน",
    "ผู้จัดการมืออาชีพไม่รับประกันกำไร; อ่านนโยบายและสินทรัพย์หลัก; ตรวจเวลารับซื้อคืนและค่าธรรมเนียม",
    "เลือกกองทุนเพราะชื่อฟังดูปลอดภัยหรือเป็นที่นิยมโดยไม่อ่านว่าลงทุนในอะไร",
    "กองทุนตราสารหนี้และกองทุนหุ้นต่างมี NAV ขึ้นลง แต่สาเหตุและระดับความผันผวนมักต่างกัน",
    "กองทุนรวมคืออะไร|กองทุนรวมเหมาะกับมือใหม่ไหม|กองทุนรวมรับประกันกำไรหรือไม่",
    "Thai SEC,กองทุนรวม,mutual fund,NAV,asset management",
    "secFund",
  ),
  entry(
    "SEC008",
    "thai_sec",
    "Fund Fact Sheet คือจุดเริ่มก่อนซื้อกองทุน",
    "Fund Fact Sheet หรือหนังสือชี้ชวนส่วนสรุปข้อมูลสำคัญช่วยให้เปรียบเทียบกองทุนประเภทเดียวกัน โดยควรอ่านนโยบายลงทุน ระดับความเสี่ยง ผลตอบแทนและความผันผวนย้อนหลัง ค่าธรรมเนียม ข้อจำกัด และข้อมูลพอร์ต ไม่ควรดูผลตอบแทนช่องเดียว",
    "เทียบกองทุนประเภทเดียวกัน; ตรวจข้อมูลวันที่ล่าสุด; ผลงานย้อนหลังไม่รับประกันอนาคต",
    "เลือกกองทุนที่ผลตอบแทนหนึ่งปีสูงสุดโดยไม่ดูความเสี่ยง ค่าธรรมเนียม และดัชนีชี้วัด",
    "กองทุน A โตมากกว่า B แต่ผันผวนกว่าและคิดค่าธรรมเนียมสูงกว่า จึงต้องเทียบกับเป้าหมายของผู้ลงทุน",
    "Fund Fact Sheet คืออะไร|ก่อนซื้อกองทุนต้องดูอะไร|เปรียบเทียบกองทุนอย่างไร",
    "Thai SEC,Fund Fact Sheet,กองทุนรวม,risk,fees,benchmark",
    "secFundInfo",
  ),
  entry(
    "SEC009",
    "thai_sec",
    "ระดับความเสี่ยงกองทุนเป็นตัวช่วยเปรียบเทียบ ไม่ใช่คำรับประกัน",
    "ระดับความเสี่ยงที่แสดงในข้อมูลกองทุนช่วยสื่อประเภทและลักษณะความเสี่ยงโดยรวม ผู้ลงทุนต้องอ่านรายละเอียดเพิ่มเติม เช่น ความผันผวน เครดิต การกระจุกตัว ค่าเงิน และสภาพคล่อง เพราะกองทุนระดับเดียวกันอาจมีพอร์ตและผลลัพธ์ต่างกัน",
    "ใช้ระดับความเสี่ยงคู่กับนโยบายลงทุน; ตรวจความเสี่ยงเฉพาะ; ความเสี่ยงต่ำกว่ายังขาดทุนได้",
    "เห็นระดับความเสี่ยงต่ำแล้วเข้าใจว่าเงินต้นไม่ลดหรือขายคืนได้ทันทีทุกวัน",
    "กองทุนสองกองอยู่ระดับเดียวกันแต่กองหนึ่งลงทุนต่างประเทศและไม่ป้องกันค่าเงิน จึงมีความเสี่ยงเพิ่มที่ต้องอ่าน",
    "ระดับความเสี่ยงกองทุนดูอย่างไร|กองทุนความเสี่ยงต่ำขาดทุนได้ไหม|ควรดูอะไรนอกจาก risk level",
    "Thai SEC,fund risk level,market risk,credit risk,currency risk,กองทุนรวม",
    "secKnowledge",
  ),
  entry(
    "SEC010",
    "thai_sec",
    "ค่าธรรมเนียมกองทุนลดผลตอบแทนสุทธิ",
    "กองทุนอาจมีค่าธรรมเนียมที่เก็บจากกองทุนและจากผู้ลงทุน เช่น ค่าจัดการ ค่าขาย หรือค่ารับซื้อคืน รายละเอียดและอัตราสูงสุดต้องเปิดเผยในเอกสารที่เกี่ยวข้อง ผู้ลงทุนควรเทียบทั้งอัตราที่เรียกเก็บจริงและบริการที่ได้รับ",
    "ค่าธรรมเนียมสะสมกระทบระยะยาว; ตรวจทั้งค่าใช้จ่ายระดับกองทุนและรายการซื้อขาย; กองทุนถูกกว่าไม่ได้ดีกว่าเสมอแต่ต้นทุนต้องสมเหตุผล",
    "ดูเฉพาะผลตอบแทนก่อนหักค่าใช้จ่ายหรือคิดว่าค่าธรรมเนียมหนึ่งเปอร์เซ็นต์ไม่มีผลเมื่อถือหลายปี",
    "หากผลตอบแทนก่อนค่าธรรมเนียม 6% และต้นทุนรวมประมาณ 1.5% ผลสุทธิก่อนภาษีและต้นทุนอื่นจะต่ำลงอย่างมีนัยสำคัญ",
    "กองทุนรวมมีค่าธรรมเนียมอะไรบ้าง|ค่าธรรมเนียมกระทบผลตอบแทนอย่างไร|ดูค่าฟีที่ไหน",
    "Thai SEC,mutual fund fees,management fee,sales charge,net return",
    "secFees",
  ),
  entry(
    "SEC011",
    "thai_sec",
    "สิทธิของผู้ถือหน่วยลงทุนมีทั้งก่อนและหลังซื้อ",
    "ก่อนลงทุน ผู้ถือหน่วยมีสิทธิได้รับข้อมูลลักษณะกองทุน ความเสี่ยง ค่าใช้จ่าย และคำเตือน หลังซื้อมีสิทธิรับข้อมูลผลดำเนินงาน พอร์ต NAV และรายงานตามที่กำหนด รวมถึงมีสิทธิร้องเรียนเมื่อพบปัญหา",
    "อ่านข้อมูลก่อนยืนยันคำสั่ง; เก็บเอกสารและรายการธุรกรรม; ใช้สิทธิสอบถามและร้องเรียน",
    "คิดว่าซื้อแล้วต้องยอมรับทุกการเปลี่ยนแปลงโดยไม่อ่านประกาศหรือสอบถามสิทธิของตน",
    "เมื่อกองทุนเปลี่ยนข้อมูลสำคัญ ผู้ถือหน่วยควรอ่านประกาศและตรวจว่ามีผลต่อเป้าหมายหรือสิทธิอย่างไร",
    "ผู้ถือหน่วยลงทุนมีสิทธิอะไร|กองทุนต้องรายงานข้อมูลอะไร|ร้องเรียนกองทุนได้ที่ไหน",
    "Thai SEC,unit holder rights,NAV,fund report,complaint,สิทธิผู้ลงทุน",
    "secRights",
  ),
  entry(
    "SEC012",
    "thai_sec",
    "ใช้หนังสือชี้ชวนและข้อมูลทางการแทนคำโฆษณา",
    "คำโฆษณามักย่อเฉพาะจุดเด่น แต่หนังสือชี้ชวนและรายงานทางการอธิบายนโยบาย เงื่อนไข ความเสี่ยง และค่าใช้จ่ายละเอียดกว่า ผู้ลงทุนควรตรวจเอกสารจากระบบหรือเว็บไซต์ทางการและดูวันที่ข้อมูลก่อนตัดสินใจ",
    "เอกสารทางการสำคัญกว่าภาพโปรโมต; ตรวจเวอร์ชันล่าสุด; ถามเมื่อข้อมูลไม่ตรงกัน",
    "ซื้อจากภาพผลตอบแทนในโซเชียลโดยไม่อ่านเชิงอรรถ ช่วงเวลาคำนวณ และคำเตือน",
    "โฆษณาบอกผลตอบแทนเด่น แต่หนังสือชี้ชวนอาจระบุความเสี่ยงค่าเงินและข้อจำกัดการขายคืนที่ต้องรู้",
    "หนังสือชี้ชวนคืออะไร|หาข้อมูลกองทุนทางการที่ไหน|ทำไมไม่ควรเชื่อโฆษณาอย่างเดียว",
    "Thai SEC,prospectus,official disclosure,advertising,MRAP,หนังสือชี้ชวน",
    "secInvestmentInfo",
  ),
  entry(
    "SEC013",
    "thai_sec",
    "ผู้ประกอบธุรกิจสินทรัพย์ดิจิทัลต้องมีใบอนุญาตตามประเภท",
    "ธุรกิจสินทรัพย์ดิจิทัลภายใต้กฎหมายไทยมีหลายประเภท เช่น ศูนย์ซื้อขาย นายหน้า ผู้ค้า ที่ปรึกษา ผู้จัดการเงินทุน และผู้ให้บริการรับฝาก ผู้ลงทุนต้องตรวจว่าบริษัทมีใบอนุญาตตรงกับบริการที่เสนอ ไม่ใช่ตรวจเพียงว่ามีชื่อบริษัทอยู่จริง",
    "ใบอนุญาตหนึ่งประเภทไม่ครอบคลุมทุกบริการ; ตรวจรายชื่อปัจจุบัน; ใช้ช่องทางติดต่อจากเว็บไซต์ทางการ",
    "บริษัทมีใบอนุญาตบางอย่างจึงเชื่อว่าบริการฝากผลตอบแทนหรือที่ปรึกษาทุกแบบได้รับอนุญาตด้วย",
    "แพลตฟอร์มที่ได้รับอนุญาตเป็นนายหน้าไม่ได้แปลว่าได้รับอนุญาตให้ให้บริการทุกประเภทโดยอัตโนมัติ",
    "เช็กใบอนุญาตคริปโตไทยอย่างไร|ผู้ประกอบธุรกิจสินทรัพย์ดิจิทัลมีกี่แบบ|ใบอนุญาตครอบคลุมทุกบริการไหม",
    "Thai SEC,digital asset,license,exchange,broker,custodial wallet",
    "secDigital",
  ),
  entry(
    "SEC014",
    "thai_sec",
    "สินทรัพย์ดิจิทัลผันผวนสูงและอาจสูญเสียเงินจำนวนมาก",
    "ราคาสินทรัพย์ดิจิทัลเปลี่ยนเร็วจากอุปสงค์ ข่าว สภาพคล่อง เทคโนโลยี และกฎเกณฑ์ ผู้ลงทุนอาจขาดทุนมากหรือไม่สามารถขายได้ตามราคาที่คาด จึงควรใช้เงินที่รับความเสียหายได้และไม่เชื่อคำรับประกันผลตอบแทน",
    "ความผันผวนสูง; สภาพคล่องและแพลตฟอร์มเป็นความเสี่ยง; ตรวจใบอนุญาตและข้อมูลสินทรัพย์ก่อนซื้อ",
    "กู้เงินหรือใช้เงินฉุกเฉินซื้อเพราะกลัวพลาด แล้วเพิ่มสถานะเมื่อราคาลดโดยไม่มีขีดจำกัด",
    "สินทรัพย์ลด 50% ต้องเพิ่ม 100% จึงกลับสู่มูลค่าเดิม แสดงว่าการฟื้นจากขาดทุนหนักทำได้ยาก",
    "คริปโตเสี่ยงอะไร|สินทรัพย์ดิจิทัลรับประกันกำไรไหม|ควรใช้เงินฉุกเฉินซื้อคริปโตหรือไม่",
    "Thai SEC,digital asset,crypto,volatility,liquidity,loss",
    "secDigitalGuide",
  ),
  entry(
    "SEC015",
    "thai_sec",
    "กระเป๋าสินทรัพย์ดิจิทัลและกุญแจมีความเสี่ยงเฉพาะ",
    "การถือสินทรัพย์ดิจิทัลเกี่ยวข้องกับกระเป๋าและกุญแจที่ใช้ควบคุมการเข้าถึง ความผิดพลาด การหลอกขอรหัส การโจมตีระบบ หรือการสูญเสียข้อมูลอาจทำให้เข้าถึงทรัพย์สินไม่ได้ ผู้ลงทุนต้องเข้าใจว่าใครเก็บกุญแจและขั้นตอนกู้คืนเป็นอย่างไร",
    "ไม่เปิดเผย seed phrase หรือรหัส; เปิดการยืนยันหลายขั้น; ตรวจผู้ให้บริการรับฝากและแผนกู้คืน",
    "ส่ง seed phrase ให้เจ้าหน้าที่ปลอมที่ทักทางแชต หรือเก็บภาพรหัสไว้ในพื้นที่ออนไลน์ที่ผู้อื่นเข้าถึงได้",
    "หากใช้ผู้รับฝาก ผู้ลงทุนพึ่งระบบควบคุมและขั้นตอนถอนของผู้ให้บริการ จึงต้องตรวจใบอนุญาตและมาตรการความปลอดภัย",
    "wallet กับ private key คืออะไร|ใครควรเก็บ seed phrase|custodial wallet เสี่ยงอะไร",
    "Thai SEC,digital wallet,private key,seed phrase,custody,cyber risk",
    "secDigital",
    "intermediate",
  ),
];

const datasets = [
  {
    file: "RAG_Approved_06_Thai_SET.csv",
    label: "SET Knowledge",
    tableName: "ThaiSetKnowledgeTable",
    officialSourceFormula:
      '=IF(OR(IFERROR(ISNUMBER(SEARCH("set.or.th",L4)),FALSE),IFERROR(ISNUMBER(SEARCH("setinvestnow.com",L4)),FALSE)),"yes","no")',
    rows: setKnowledge,
  },
  {
    file: "RAG_Approved_07_Thai_SEC.csv",
    label: "SEC Knowledge",
    tableName: "ThaiSecKnowledgeTable",
    officialSourceFormula:
      '=IFERROR(IF(ISNUMBER(SEARCH("sec.or.th",L4)),"yes","no"),"no")',
    rows: secKnowledge,
  },
];

function csvEscape(value) {
  return `"${String(value ?? "").replaceAll('"', '""')}"`;
}

function toCsv(rows) {
  const lines = [columns.map(csvEscape).join(",")];
  for (const row of rows) {
    lines.push(columns.map((column) => csvEscape(row[column])).join(","));
  }
  return `${lines.join("\r\n")}\r\n`;
}

await fs.mkdir(knowledgeDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

for (const dataset of datasets) {
  await fs.writeFile(
    path.join(knowledgeDir, dataset.file),
    toCsv(dataset.rows),
    "utf8",
  );
}

const allRows = datasets.flatMap((dataset) =>
  dataset.rows.map((row) => ({ ...row, dataset_file: dataset.file })),
);
const uniqueSources = Object.entries(sources).map(([key, [name, url]]) => [
  key,
  name,
  new URL(url).hostname,
  url,
  reviewedOn,
]);

const workbook = Workbook.create();
const summary = workbook.worksheets.add("Review Summary");
const setSheet = workbook.worksheets.add("SET Knowledge");
const secSheet = workbook.worksheets.add("SEC Knowledge");
const sourceSheet = workbook.worksheets.add("Sources");
const qaSheet = workbook.worksheets.add("QA Checks");

const titleStyle = {
  fill: "#153B5B",
  font: { name: "Tahoma", bold: true, color: "#FFFFFF", size: 16 },
  verticalAlignment: "center",
};
const headerStyle = {
  fill: "#2B6F8E",
  font: { name: "Tahoma", bold: true, color: "#FFFFFF", size: 10 },
  wrapText: true,
  verticalAlignment: "center",
};
const bodyStyle = {
  font: { name: "Tahoma", size: 9 },
  wrapText: true,
  verticalAlignment: "top",
  borders: {
    insideHorizontal: { style: "thin", color: "#DCE5EA" },
  },
};

summary.showGridLines = false;
summary.getRange("A1:F1").merge();
summary.getRange("A1").values = [["Invest Learning Bot — Thailand RAG Knowledge Review"]];
summary.getRange("A1:F1").format = titleStyle;
summary.getRange("A1:F1").format.rowHeight = 34;
summary.getRange("A3:B9").values = [
  ["Metadata", "Value"],
  ["Dataset release", "Thailand Market Knowledge v1"],
  ["Reviewed on", reviewedOn],
  ["Approved rows", null],
  ["Dataset files", datasets.length],
  ["Official sources", null],
  ["Language", "Thai with English retrieval keywords"],
];
summary.getRange("B6").formulas = [["=COUNTA('SET Knowledge'!A4:A18)+COUNTA('SEC Knowledge'!A4:A18)"]];
summary.getRange("B8").formulas = [[`=COUNTA(Sources!A4:A${uniqueSources.length + 3})`]];
summary.getRange("A3:B3").format = headerStyle;
summary.getRange("A4:B9").format = {
  font: { name: "Tahoma", size: 10 },
  borders: { insideHorizontal: { style: "thin", color: "#DCE5EA" } },
};
summary.getRange("A11:F11").merge();
summary.getRange("A11").values = [["Review rules"]];
summary.getRange("A11:F11").format = {
  fill: "#D7EDF4",
  font: { name: "Tahoma", bold: true, color: "#153B5B", size: 11 },
};
summary.getRange("A12:F17").merge(true);
summary.getRange("A12:A17").values = [
  ["Use only rows marked approved_for_rag=yes."],
  ["Every row must use an official SET, SET InvestNow, or Thai SEC source."],
  ["Explanations are educational and must not promise profit or give personal advice."],
  ["Each text field must be at least 80 characters for useful RAG grounding."],
  ["Questions and tags include Thai and English phrasing for easier retrieval."],
  ["Review again when SET products, Thai SEC guidance, or regulations materially change."],
];
summary.getRange("A12:F17").format = {
  font: { name: "Tahoma", size: 10 },
  wrapText: true,
  verticalAlignment: "top",
};
summary.getRange("A:A").format.columnWidth = 25;
summary.getRange("B:B").format.columnWidth = 42;
summary.getRange("C:F").format.columnWidth = 15;

function buildKnowledgeSheet(sheet, dataset) {
  const rows = dataset.rows;
  const endRow = rows.length + 3;
  const headers = [
    ...columns,
    "dataset_file",
    "id_count",
    "text_length",
    "official_source",
  ];
  sheet.showGridLines = false;
  sheet.getRange("A1:T1").merge();
  sheet.getRange("A1").values = [[`${dataset.label} — approved RAG rows`]];
  sheet.getRange("A1:T1").format = titleStyle;
  sheet.getRangeByIndexes(2, 0, 1, headers.length).values = [headers];
  sheet.getRangeByIndexes(2, 0, 1, headers.length).format = headerStyle;
  sheet.getRangeByIndexes(3, 0, rows.length, columns.length + 1).values =
    rows.map((row) => [
      ...columns.map((column) => row[column]),
      dataset.file,
    ]);
  sheet.getRange("R4").formulas = [[`=COUNTIF($A$4:$A$${endRow},A4)`]];
  sheet.getRange(`R4:R${endRow}`).fillDown();
  sheet.getRange("S4").formulas = [["=LEN(E4)"]];
  sheet.getRange(`S4:S${endRow}`).fillDown();
  sheet.getRange("T4").formulas = [[dataset.officialSourceFormula]];
  sheet.getRange(`T4:T${endRow}`).fillDown();
  sheet.getRange(`A4:T${endRow}`).format = bodyStyle;
  sheet.freezePanes.freezeRows(3);
  sheet.freezePanes.freezeColumns(4);
  sheet.tables.add(`A3:T${endRow}`, true, dataset.tableName).style = "TableStyleMedium2";
  const widths = [
    11, 16, 12, 38, 68, 48, 48, 48, 48, 34, 38, 62, 14, 10, 16, 10, 38, 10,
    12, 15,
  ];
  widths.forEach((width, index) => {
    sheet.getRangeByIndexes(0, index, endRow, 1).format.columnWidth = width;
  });
  return endRow;
}

const setEndRow = buildKnowledgeSheet(setSheet, datasets[0]);
const secEndRow = buildKnowledgeSheet(secSheet, datasets[1]);

sourceSheet.showGridLines = false;
sourceSheet.getRange("A1:E1").merge();
sourceSheet.getRange("A1").values = [["Official source register"]];
sourceSheet.getRange("A1:E1").format = titleStyle;
sourceSheet.getRange("A3:E3").values = [[
  "source_id",
  "source_name",
  "domain",
  "source_url",
  "reviewed_on",
]];
sourceSheet.getRange("A3:E3").format = headerStyle;
sourceSheet.getRangeByIndexes(3, 0, uniqueSources.length, 5).values = uniqueSources;
sourceSheet.getRange(`A4:E${uniqueSources.length + 3}`).format = bodyStyle;
sourceSheet.freezePanes.freezeRows(3);
sourceSheet.tables.add(
  `A3:E${uniqueSources.length + 3}`,
  true,
  "ThailandOfficialSourcesTable",
).style = "TableStyleMedium4";
[20, 46, 28, 76, 16].forEach((width, index) => {
  sourceSheet.getRangeByIndexes(
    0,
    index,
    uniqueSources.length + 3,
    1,
  ).format.columnWidth = width;
});

qaSheet.showGridLines = false;
qaSheet.getRange("A1:F1").merge();
qaSheet.getRange("A1").values = [["Thailand dataset quality checks"]];
qaSheet.getRange("A1:F1").format = titleStyle;
qaSheet.getRange("A3:F3").values = [[
  "Check",
  "Actual",
  "Expected",
  "Difference",
  "Status",
  "Notes",
]];
qaSheet.getRange("A3:F3").format = headerStyle;
qaSheet.getRange("A4:A13").values = [
  ["Total approved rows"],
  ["SET rows"],
  ["SEC rows"],
  ["Missing IDs"],
  ["Duplicate IDs"],
  ["Missing titles"],
  ["Missing source URLs"],
  ["Rows not approved"],
  ["Text shorter than 80 characters"],
  ["Sources outside official domains"],
];
qaSheet.getRange("B4:B13").formulas = [
  [`=COUNTA('SET Knowledge'!A4:A${setEndRow})+COUNTA('SEC Knowledge'!A4:A${secEndRow})`],
  [`=COUNTA('SET Knowledge'!A4:A${setEndRow})`],
  [`=COUNTA('SEC Knowledge'!A4:A${secEndRow})`],
  [`=COUNTBLANK('SET Knowledge'!A4:A${setEndRow})+COUNTBLANK('SEC Knowledge'!A4:A${secEndRow})`],
  [`=COUNTIF('SET Knowledge'!R4:R${setEndRow},">1")+COUNTIF('SEC Knowledge'!R4:R${secEndRow},">1")`],
  [`=COUNTBLANK('SET Knowledge'!D4:D${setEndRow})+COUNTBLANK('SEC Knowledge'!D4:D${secEndRow})`],
  [`=COUNTBLANK('SET Knowledge'!L4:L${setEndRow})+COUNTBLANK('SEC Knowledge'!L4:L${secEndRow})`],
  [`=COUNTIF('SET Knowledge'!O4:O${setEndRow},"<>yes")+COUNTIF('SEC Knowledge'!O4:O${secEndRow},"<>yes")`],
  [`=COUNTIF('SET Knowledge'!S4:S${setEndRow},"<80")+COUNTIF('SEC Knowledge'!S4:S${secEndRow},"<80")`],
  [`=COUNTIF('SET Knowledge'!T4:T${setEndRow},"<>yes")+COUNTIF('SEC Knowledge'!T4:T${secEndRow},"<>yes")`],
];
qaSheet.getRange("C4:C13").values = [
  [allRows.length],
  [setKnowledge.length],
  [secKnowledge.length],
  [0],
  [0],
  [0],
  [0],
  [0],
  [0],
  [0],
];
qaSheet.getRange("D4").formulas = [["=B4-C4"]];
qaSheet.getRange("D4:D13").fillDown();
qaSheet.getRange("E4").formulas = [['=IF(D4=0,"OK","FAIL")']];
qaSheet.getRange("E4:E13").fillDown();
qaSheet.getRange("F4:F13").values = [
  ["Must equal the number of authored rows"],
  ["SET-specific beginner knowledge"],
  ["Thai SEC investor-protection knowledge"],
  ["Every row needs a stable ID"],
  ["Duplicate IDs must remain zero"],
  ["Titles appear in RAG references"],
  ["Every answer must be auditable"],
  ["Only approved rows are indexed"],
  ["Short rows usually lack enough grounding context"],
  ["SET rows use SET domains; SEC rows use sec.or.th subdomains"],
];
qaSheet.getRange("A4:F13").format = {
  font: { name: "Tahoma", size: 10 },
  wrapText: true,
  borders: { insideHorizontal: { style: "thin", color: "#DCE5EA" } },
};
qaSheet.getRange("E4:E13").conditionalFormats.add("containsText", {
  text: "OK",
  format: { fill: "#D1FAE5", font: { bold: true, color: "#065F46" } },
});
qaSheet.getRange("E4:E13").conditionalFormats.add("containsText", {
  text: "FAIL",
  format: { fill: "#FEE2E2", font: { bold: true, color: "#991B1B" } },
});
[38, 14, 14, 14, 14, 58].forEach((width, index) => {
  qaSheet.getRangeByIndexes(0, index, 14, 1).format.columnWidth = width;
});

const inspections = [];
inspections.push((await workbook.inspect({
  kind: "table",
  range: "Review Summary!A3:B9",
  include: "values,formulas",
  tableMaxRows: 10,
  tableMaxCols: 2,
})).ndjson);
inspections.push((await workbook.inspect({
  kind: "table",
  range: "QA Checks!A3:F13",
  include: "values,formulas",
  tableMaxRows: 14,
  tableMaxCols: 6,
})).ndjson);
inspections.push((await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
})).ndjson);
await fs.writeFile(
  path.join(outputDir, "inspection.ndjson"),
  inspections.join("\n"),
  "utf8",
);

const renders = [
  ["Review Summary", "A1:F17", "review_summary.png"],
  ["SET Knowledge", "A1:I10", "set_knowledge_left.png"],
  ["SET Knowledge", "J1:T10", "set_knowledge_right.png"],
  ["SEC Knowledge", "A1:I10", "sec_knowledge_left.png"],
  ["SEC Knowledge", "J1:T10", "sec_knowledge_right.png"],
  ["Sources", `A1:E${uniqueSources.length + 3}`, "sources.png"],
  ["QA Checks", "A1:F13", "qa_checks.png"],
];
for (const [sheetName, range, fileName] of renders) {
  const preview = await workbook.render({
    sheetName,
    range,
    scale: 1,
    format: "png",
  });
  await fs.writeFile(
    path.join(previewDir, fileName),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const output = await SpreadsheetFile.exportXlsx(workbook);
const workbookPath = path.join(
  outputDir,
  "thailand_rag_knowledge_review.xlsx",
);
await output.save(workbookPath);

console.log(JSON.stringify({
  rows: allRows.length,
  files: datasets.map((dataset) => dataset.file),
  sources: uniqueSources.length,
  workbook: workbookPath,
}));
