from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd
import streamlit as st


REPORT_RESULTS_KEY = "report_results_by_page"


def begin_results(page):
    """Replace this page's previous snapshot, including when a query returns nothing."""
    snapshots = st.session_state.setdefault(REPORT_RESULTS_KEY, {})
    snapshots[page] = {}
    return snapshots[page]


def make_report(sections, file_format, title, settings_title, word_limit):
    output = BytesIO()
    if file_format == "Excel":
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            for name, filters, frame, count in sections:
                header = [title, name, count, *filters]
                sheet_name = name.rsplit(" / ", 1)[-1]
                frame.to_excel(writer, sheet_name=sheet_name, startrow=len(header) + 1, index=False)
                sheet = writer.sheets[sheet_name]
                for row, value in enumerate(header, 1):
                    sheet.cell(row, 1, value)
                sheet.freeze_panes = sheet.cell(len(header) + 3, 1)
                for cell in sheet[len(header) + 2]:
                    sheet.column_dimensions[cell.column_letter].width = max(18, len(str(cell.value)) + 3)
    elif file_format == "Word":
        from docx import Document
        from docx.enum.section import WD_ORIENT

        doc = Document()
        layout = doc.sections[0]
        layout.orientation = WD_ORIENT.LANDSCAPE
        layout.page_width, layout.page_height = layout.page_height, layout.page_width
        doc.add_heading(title, 0)
        for index, (name, filters, frame, count) in enumerate(sections):
            if index:
                doc.add_page_break()
            doc.add_heading(name, level=1)
            doc.add_paragraph("\n".join(filters))
            doc.add_paragraph(count)
            table = doc.add_table(rows=1, cols=len(frame.columns))
            table.style = "Table Grid"
            for cell, column in zip(table.rows[0].cells, frame.columns):
                cell.text = str(column)
            for row in frame.head(word_limit).itertuples(index=False, name=None):
                for cell, value in zip(table.add_row().cells, row):
                    cell.text = "" if pd.isna(value) else str(value)
        doc.save(output)
    else:
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            notes = []
            for name, filters, frame, count in sections:
                csv_name = name.rsplit(" / ", 1)[-1] + ".csv"
                archive.writestr(csv_name, frame.to_csv(index=False).encode("utf-8-sig"))
                notes.append("\n".join([name, count, *filters]))
            archive.writestr(settings_title + ".txt", "\n\n".join(notes).encode("utf-8-sig"))
    return output.getvalue()
