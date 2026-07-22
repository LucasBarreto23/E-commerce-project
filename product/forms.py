from django.forms.models import BaseInlineFormSet


class RequiredVariant(BaseInlineFormSet):
    def _construct_form(self, i, **kwargs):
        form = super(RequiredVariant, self)._construct_form(i, **kwargs)
        form.empty_permitted = False
        return form