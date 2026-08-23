from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings
from utils.pdf_converter.base_pdf_converter import BasePdfConverter, BasePdfConverterBuilder
from utils.pdf_converter.tencent_pdf_converter import TencentPdfConverterBuilder
from utils.pdf_converter.test_mode_pdf_converter import TestModePdfConverterBuilder

builders: tuple[BasePdfConverterBuilder, ...] = (
    TencentPdfConverterBuilder(),
    TestModePdfConverterBuilder(),
)

name_builder_dict: dict[str, BasePdfConverterBuilder] = {
    builder.name(): builder for builder in builders
}


class PdfConverterProvider:
    @staticmethod
    def get_converter(converter_name: str, **kwargs) -> BasePdfConverter:
        if settings.test_mode:
            converter_name = "test-mode"
        scope = settings.get_helper_scope("pdf_converter", converter_name)
        if converter_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"converter_name {converter_name} not found for PdfConverter.")
        builder = name_builder_dict[converter_name]
        return builder.create(**scope, **kwargs)
