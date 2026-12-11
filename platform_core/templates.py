"""Portable workspace metadata, without credentials or membership grants."""
from . import projects
from .security import Invalid


def export_template(db, actor, key):
    project = projects.require(db, actor, key, 'read')
    return {
        'version': 1,
        'name': project['name'],
        'environment': project['environment'],
    }


def import_template(db, actor, template, name=None):
    if not isinstance(template, dict) or set(template) != {'version', 'name', 'environment'}:
        raise Invalid('Unexpected template fields')
    if type(template['version']) is not int or template['version'] != 1:
        raise Invalid('Unsupported template version')
    if not isinstance(template['name'], str) or not isinstance(template['environment'], str):
        raise Invalid('Invalid template metadata')
    return projects.create(db, actor, template['name'] if name is None else name,
                           template['environment'])
