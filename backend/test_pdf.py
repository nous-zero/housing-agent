import anthropic, base64, time, os
from dotenv import load_dotenv
load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

pdf_path = r"C:\Project\housing-agent\backend\2025년_장기미임대매입임대주택수시입주자모집공고문_2025_11_28__.pdf"

with open(pdf_path, "rb") as f:
    pdf_content = f.read()

pdf_base64 = base64.standard_b64encode(pdf_content).decode("utf-8")
file_size = len(pdf_content) / (1024 * 1024)
print(f"PDF 크기: {file_size:.2f} MB")

start_time = time.time()
message = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    messages=[{"role": "user", "content": [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_base64}},
        {"type": "text", "text": "이 공고문에서 다음 정보를 JSON으로 추출: 1)공고명 2)임대유형 3)신청자격(연령,소득,혼인여부) 4)우선순위조건 5)보증금/월세 6)신청기간"}
    ]}]
)
end_time = time.time()

print(f"분석 소요시간: {end_time - start_time:.2f}초")
print(f"입력 토큰: {message.usage.input_tokens:,}")
print(f"출력 토큰: {message.usage.output_tokens:,}")
cost = (message.usage.input_tokens/1000000)*3 + (message.usage.output_tokens/1000000)*15
print(f"예상 비용: ${cost:.4f}")
print(f"\n분석 결과:")
print(message.content[0].text)