from utils.misc.exceptions import AIPackException, StatusCode
from utils.pdf_converter.base_pdf_converter import BasePdfConverter, BasePdfConverterBuilder
from utils.pdf_converter.tencent_pdf_converter import TencentPdfConverterBuilder

builders: tuple[BasePdfConverterBuilder, ...] = (
    TencentPdfConverterBuilder(),
)

name_builder_dict: dict[str, BasePdfConverterBuilder] = {
    builder.name(): builder for builder in builders
}


class PdfConverterProvider:
    @staticmethod
    def get_converter(converter_name: str, **kwargs) -> BasePdfConverter:
        if converter_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"converter_name {converter_name} not found for PdfConverter.")
        builder = name_builder_dict[converter_name]
        return builder.create(**kwargs)
