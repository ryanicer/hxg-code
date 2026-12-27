"""日志脱敏工具：禁止把令牌、API Key、验证码等明文写入 stdout 或日志。"""


def mask_secret(value, visible=4):
    """返回敏感值的脱敏表示，绝不返回完整明文。"""
    if value is None:
        return '<none>'
    text = str(value)
    if not text:
        return '<empty>'
    if len(text) <= visible * 2:
        return f'*** (len={len(text)})'
    return f'***{text[-visible:]} (len={len(text)})'


def mask_phone(phone):
    """手机号中间四位打码。"""
    text = str(phone or '')
    if len(text) >= 7:
        return f'{text[:3]}****{text[-4:]}'
    return mask_secret(text)
