# -*- coding: utf-8 -*-
"""Runs one command of the MCP server inside ArcGIS Pro. Not meant to be opened by hand."""

import json
import os
import sys

import arcpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import urban_cad  # noqa: E402


class Toolbox:
    def __init__(self):
        self.label = "Urban CAD-GIS link"
        self.alias = "urbancadlink"
        self.tools = [Run]


class Run:
    def __init__(self):
        self.label = "Run"
        self.description = "Used by Urban CAD-GIS MCP."
        self.canRunInBackground = False  # the open project is only reachable from the foreground

    def getParameterInfo(self):
        return [
            arcpy.Parameter(name, name, "Input", "GPString", "Required")
            for name in ("ask", "answer")
        ]

    def execute(self, parameters, messages):
        ask, answer = (p.valueAsText for p in parameters)
        with open(ask, encoding="utf-8") as stream:
            request = json.load(stream)
        reply = urban_cad.run(request["command"], request["args"])
        with open(answer, "w", encoding="utf-8") as stream:
            json.dump(reply, stream, ensure_ascii=False, default=str)
