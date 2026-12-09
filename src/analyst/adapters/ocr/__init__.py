"""Image adapters: the image-text providers (OCR on the CPU, a scripted fake) and the chart extractor
that reads the channel's colored level labels off a screenshot (architecture: ``adapters/ocr/``).

A provider choice is resolved once at composition: the chart extractor takes the image-text
provider it is built on, and a profile takes the chart extractor it asks. Nothing here is imported by
the domain or the ports.
"""
