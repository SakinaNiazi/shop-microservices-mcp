# Shop — Web Services M2 SIA

Lab 1: the Inventory service, behind two doors.

## Run it

    python -m uvicorn services.inventory.main:app --reload --port 8000

## Questions

1. In section 3, what status line did `DELETE /products/42` return, and what did the `allow` header say? Why that answer rather than a 404?

When I sent DELETE /products/42, the server answered HTTP/1.1 405 Method Not Allowed, and the allow header said GET. It did not answer 404 because the resource exists: /products/42 works with GET. The only problem is the method, since my service allows only GET on that path. A 404 would mean "nothing here", which would be false. The 405 with allow: GET tells the client exactly what it can do instead.

2. In section 4.5 the SOAP call failed. What did the HTTP status line say? Name one piece of infrastructure that is misled by it, and what it does wrong as a result.

The status line said HTTP/1.1 200 OK, even though product 99 does not exist. The failure is invisible at the HTTP level: anything that reads only the status line sees a success, and the error exists only inside the XML body, where only a SOAP client looks. A monitoring dashboard is misled by this. It judges success by the status code, so it records the failed request as a success, the error rate stays at 0%, and the team never learns that customers cannot find products. Through the REST door the same failure is a 404, which the dashboard would count as an error.

3. Which of the two doors could a colleague use tomorrow without asking you anything? List precisely what they would need in each case.

Strictly, neither door can be used tomorrow without asking me. REST is much closer. A colleague needs the URL (/products/{id}) and the method (GET), and /docs lists the routes and shows that the id is an integer in the path. But /docs does not say what a product contains, because the response example is just "string". They would have to ask me, or call it and look, to learn the fields id, name, price_eur and stock.

For SOAP, they would need the URL, the fact that it is always POST, the exact envelope, the two namespaces (http://www.w3.org/2003/05/soap-envelope and http://shop.example.com/), and the element names (GetProduct, id). In a real SOAP setup that description would be a WSDL file, but I have not written one, so they would have to ask me for all of it. Lab 2 closes the REST gap with typed models and an OpenAPI contract.