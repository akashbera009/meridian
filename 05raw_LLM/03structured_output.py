from google import genai
from pydantic import BaseModel, Field
from typing import List, Optional
import os 
from dotenv import load_dotenv
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

class Ingredient(BaseModel):
    name: str = Field(description="Name of the ingredient.")
    quantity: str = Field(description="Quantity of the ingredient, including units.")

class Recipe(BaseModel):
    recipe_name: str = Field(description="The name of the recipe.")
    prep_time_minutes: Optional[int] = Field(description="Optional time in minutes to prepare the recipe.")
    ingredients: List[Ingredient]
    instructions: List[str]


client = genai.Client(
    api_key=GEMINI_API_KEY
)
prompt = """
Please extract the recipe from the following text.
The user wants to make delicious chocolate chip cookies.
They need 2 and 1/4 cups of all-purpose flour, 1 teaspoon of baking soda,
1 teaspoon of salt, 1 cup of unsalted butter (softened), 3/4 cup of granulated sugar,
3/4 cup of packed brown sugar, 1 teaspoon of vanilla extract, and 2 large eggs.
For the best part, they'll need 2 cups of semisweet chocolate chips.
First, preheat the oven to 375°F (190°C). Then, in a small bowl, whisk together the flour,
baking soda, and salt. In a large bowl, cream together the butter, granulated sugar, and brown sugar
until light and fluffy. Beat in the vanilla and eggs, one at a time. Gradually beat in the dry
ingredients until just combined. Finally, stir in the chocolate chips. Drop by rounded tablespoons
onto ungreased baking sheets and bake for 9 to 11 minutes.
"""

interaction = client.interactions.create(
    # model="gemini-2.5-flash",
    model="gemini-3.6-flash",
    input=prompt,
    response_format={
        "type": "text",
        "mime_type": "application/json",
        "schema":Recipe.model_json_schema()
    }
)
# print(interaction.output_text)

recipe = Recipe.model_validate_json(interaction.output_text)
print(recipe)

# without structured response 
'''
Here is the extracted recipe:

# Chocolate Chip Cookies

### **Ingredients**
* 2 and 1/4 cups all-purpose flour
* 1 teaspoon baking soda
* 1 teaspoon salt
* 1 cup unsalted butter, softened
* 3/4 cup granulated sugar
* 3/4 cup packed brown sugar
* 1 teaspoon vanilla extract
* 2 large eggs
* 2 cups semisweet chocolate chips

---

### **Instructions**

1. **Preheat the oven** to 375°F (190°C).
2. **Mix dry ingredients:** In a small bowl, whisk together the flour, baking soda, and salt.
3. **Cream butter and sugars:** In a large bowl, cream together the softened butter, granulated sugar, and brown sugar until light and fluffy.
4. **Add wet ingredients:** Beat in the vanilla extract and eggs, one at a time.
5. **Combine:** Gradually beat in the dry ingredient mixture until just combined.
6. **Add chocolate chips:** Fold/stir in the chocolate chips.
7. **Portion:** Drop dough by rounded tablespoons onto ungreased baking sheets.
8. **Bake:** Bake for 9 to 11 minutes until golden brown.
'''

# with structure response 
# recipe_name='Chocolate Chip Cookies' prep_time_minutes=None ingredients=[Ingredient(name='all-purpose flour', quantity='2 and 1/4 cups'), Ingredient(name='baking soda', quantity='1 teaspoon'), Ingredient(name='salt', quantity='1 teaspoon'), Ingredient(name='unsalted butter (softened)', quantity='1 cup'), Ingredient(name='granulated sugar', quantity='3/4 cup'), Ingredient(name='packed brown sugar', quantity='3/4 cup'), Ingredient(name='vanilla extract', quantity='1 teaspoon'), Ingredient(name='large eggs', quantity='2'), Ingredient(name='semisweet chocolate chips', quantity='2 cups')] instructions=['Preheat the oven to 375°F (190°C).', 'In a small bowl, whisk together the flour, baking soda, and salt.', 'In a large bowl, cream together the butter, granulated sugar, and brown sugar until light and fluffy.', 'Beat in the vanilla and eggs, one at a time.', 'Gradually beat in the dry ingredients until just combined.', 'Stir in the chocolate chips.', 'Drop by rounded tablespoons onto ungreased baking sheets and bake for 9 to 11 minutes.']
'''
recipe_name = 'Chocolate Chip Cookies'

prep_time_minutes = None

ingredients = [
    Ingredient(
        name='all-purpose flour',
        quantity='2 and 1/4 cups'
    ),
    Ingredient(
        name='baking soda',
        quantity='1 teaspoon'
    ),
    Ingredient(
        name='salt',
        quantity='1 teaspoon'
    ),
    Ingredient(
        name='unsalted butter (softened)',
        quantity='1 cup'
    ),
    Ingredient(
        name='granulated sugar',
        quantity='3/4 cup'
    ),
    Ingredient(
        name='packed brown sugar',
        quantity='3/4 cup'
    ),
    Ingredient(
        name='vanilla extract',
        quantity='1 teaspoon'
    ),
    Ingredient(
        name='large eggs',
        quantity='2'
    ),
    Ingredient(
        name='semisweet chocolate chips',
        quantity='2 cups'
    )
]

instructions = [
    'Preheat the oven to 375°F (190°C).',
    'In a small bowl, whisk together the flour, baking soda, and salt.',
    'In a large bowl, cream together the butter, granulated sugar, and brown sugar until light and fluffy.',
    'Beat in the vanilla and eggs, one at a time.',
    'Gradually beat in the dry ingredients until just combined.',
    'Stir in the chocolate chips.',
    'Drop by rounded tablespoons onto ungreased baking sheets and bake for 9 to 11 minutes.'
]
'''